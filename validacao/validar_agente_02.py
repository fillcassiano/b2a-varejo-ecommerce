#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Validador do Agente 02 — Previsão e Reposição (Varejo). NÃO importa o
código do agente.

Confere, de forma independente:
 1) o conjunto de SKUs com sugestão é exatamente o conjunto de alertas do
    Agente 01 segundo o gabarito (rupturas + abaixo do mínimo), menos os
    itens em que estoque + trânsito já cobrem o alvo ("sem sugestão");
 2) a quantidade de cada sugestão = teto(média diária 30d × 30 + mínimo
    − estoque − trânsito), recalculada do zero;
 3) urgência, fornecedor usual e prazo batem com a base;
 4) data limite = esgotamento − prazo (ou a referência, se PEDIR JÁ);
 5) falha limpa: sem produtos.csv, o agente sai com código 2.

Uso: python3 validacao/validar_agente_02.py [--dados PASTA]
Sai com 0 se tudo confere; 1 listando as divergências.
Somente biblioteca padrão do Python 3.
"""

import argparse
import csv
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

ERROS = []
NIVEIS = ["CRÍTICA", "ALTA", "MÉDIA", "BAIXA"]


def ok(cond, msg):
    print(("✔ " if cond else "✘ ") + msg)
    if not cond:
        ERROS.append(msg)
    return cond


def ler_csv(caminho, colunas):
    with caminho.open(newline="", encoding="utf-8-sig") as f:
        leitor = csv.DictReader(f)
        for c in colunas:
            if c not in leitor.fieldnames:
                print(f"ERRO: coluna {c} ausente em {caminho.name}", file=sys.stderr)
                sys.exit(1)
        return list(leitor)


def parse_data(texto):
    d, m, a = (int(p) for p in texto.strip().split("/"))
    return date(a, m, d)


def main():
    base = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="Validador do Agente 02 — Reposição")
    parser.add_argument("--dados", default=str(base / "dados"))
    parser.add_argument("--relatorio", default=str(base / "agentes" / "saidas" / "relatorio_reposicao.md"))
    args = parser.parse_args()
    dados = Path(args.dados)
    gab = json.loads((dados / "gabarito.json").read_text(encoding="utf-8"))

    estoque = {l["sku"]: l for l in ler_csv(
        dados / "estoque.csv", ["sku", "estoque_atual", "estoque_minimo", "giro"])}
    produtos = {l["sku"]: l for l in ler_csv(
        dados / "produtos.csv", ["sku", "fornecedor_id"])}
    fornecedores = {l["fornecedor_id"]: l for l in ler_csv(
        dados / "fornecedores.csv", ["fornecedor_id", "nome", "prazo_prometido_dias"])}
    vendas = ler_csv(dados / "vendas.csv", ["data", "sku", "quantidade"])
    transito_l = ler_csv(dados / "transito.csv", ["sku", "quantidade"])
    datas = [date.fromisoformat(l["data"]) for l in vendas]
    referencia = max(datas)
    corte = referencia - timedelta(days=29)
    v30, ultima = {}, {}
    for l, d in zip(vendas, datas):
        if l["sku"] not in estoque:
            continue
        if d >= corte:
            v30[l["sku"]] = v30.get(l["sku"], 0) + int(l["quantidade"])
        if l["sku"] not in ultima or d > ultima[l["sku"]]:
            ultima[l["sku"]] = d
    transito = {}
    for l in transito_l:
        if l["sku"] in estoque:
            transito[l["sku"]] = transito.get(l["sku"], 0) + int(l["quantidade"])

    # Recálculo independente: alertas (regras 1–5) e sugestões.
    esperado, sem_sugestao = {}, {}
    for sku, l in estoque.items():
        bruto = (l["estoque_minimo"] or "").strip()
        if bruto == "":
            continue
        minimo, atual = int(bruto), int(l["estoque_atual"])
        media = v30.get(sku, 0) / 30
        cob = atual / media if media > 0 else None
        dias = (referencia - ultima[sku]).days if sku in ultima else 10 ** 6
        zerado, abaixo = atual == 0, atual < minimo
        if dias >= 60 and (zerado or abaixo):
            continue
        if not zerado and not abaixo:
            continue
        if zerado:
            nivel = "CRÍTICA" if l["giro"].strip().lower() in ("alto", "medio") else "MÉDIA"
        elif cob is None:
            nivel = "BAIXA"
        elif cob < 3:
            nivel = "ALTA"
        elif cob <= 7:
            nivel = "MÉDIA"
        else:
            nivel = "BAIXA"
        if transito.get(sku, 0) > 0 and atual + transito[sku] >= minimo:
            nivel = NIVEIS[min(NIVEIS.index(nivel) + 1, 3)]
        qtd = math.ceil(media * 30 + minimo - atual - transito.get(sku, 0))
        fid = produtos[sku]["fornecedor_id"]
        prazo = int(fornecedores[fid]["prazo_prometido_dias"])
        if qtd <= 0:
            sem_sugestao[sku] = nivel
            continue
        esgota = referencia if cob is None else referencia + timedelta(days=int(cob))
        limite = esgota - timedelta(days=prazo)
        pedir_ja = limite <= referencia
        if pedir_ja:
            limite = referencia
        esperado[sku] = {"nivel": nivel, "qtd": qtd, "fid": fid,
                         "prazo": prazo, "limite": limite, "pedir_ja": pedir_ja}

    texto = Path(args.relatorio).read_text(encoding="utf-8")
    bloco = texto.split("## Sugestões de compra", 1)[1].split("\n## ", 1)[0]
    obtido = {}
    for linha in bloco.splitlines():
        if not linha.startswith("|") or linha.startswith("|---") or "SKU" in linha:
            continue
        c = [x.strip() for x in linha.strip("|").split("|")]
        if len(c) < 11 or not c[0]:
            continue
        qtd = int(c[7].replace("*", "").split()[0].replace(".", ""))
        fid = re.search(r"\((F\d+)\)\s*$", c[8]).group(1)
        limite_txt = c[10]
        obtido[c[0]] = {"nivel": c[2], "qtd": qtd, "fid": fid,
                        "prazo": int(c[9].replace("dias", "").strip()),
                        "limite": parse_data(limite_txt.split("—")[0]),
                        "pedir_ja": "PEDIR JÁ" in limite_txt}
    ok(set(obtido) == set(esperado),
       f"conjunto com sugestão: relatório {sorted(obtido)} == recálculo {sorted(esperado)}")
    ok(set(esperado) | set(sem_sugestao)
       == set(gab["rupturas"]) | set(gab["abaixo_do_minimo"]),
       "alertas considerados == gabarito (rupturas + abaixo do mínimo)")
    for sku, e in esperado.items():
        if sku not in obtido:
            continue
        o = obtido[sku]
        ok(o["qtd"] == e["qtd"], f"{sku}: quantidade {o['qtd']} == fórmula {e['qtd']}")
        ok(o["nivel"] == e["nivel"] and o["fid"] == e["fid"]
           and o["prazo"] == e["prazo"],
           f"{sku}: urgência/fornecedor/prazo batem com a base")
        ok(o["limite"] == e["limite"] and o["pedir_ja"] == e["pedir_ja"],
           f"{sku}: data limite {o['limite']} == recálculo {e['limite']}")
    if "## Sem sugestão de compra" in texto:
        bloco2 = texto.split("## Sem sugestão de compra", 1)[1].split("\n## ", 1)[0]
        obt_sem = {l.strip("|").split("|")[0].strip() for l in bloco2.splitlines()
                   if l.startswith("|") and not l.startswith("|---") and "SKU" not in l}
        ok(obt_sem == set(sem_sugestao),
           f"sem sugestão: relatório {sorted(obt_sem)} == recálculo {sorted(sem_sugestao)}")

    agente = base / "agentes" / "agente_02_reposicao.py"
    with tempfile.TemporaryDirectory() as tmp:
        quebrada = Path(tmp) / "dados"
        shutil.copytree(dados, quebrada)
        (quebrada / "produtos.csv").unlink()
        saida_q = Path(tmp) / "q.md"
        proc = subprocess.run([sys.executable, str(agente), "--dados",
                               str(quebrada), "--saida", str(saida_q)],
                              capture_output=True, text=True)
        ok(proc.returncode == 2 and not saida_q.exists(),
           "falha limpa: sem produtos.csv -> exit 2, sem relatório")

    if ERROS:
        print(f"\nDIVERGÊNCIAS: {len(ERROS)}")
        return 1
    print("\nVALIDAÇÃO OK: nenhuma divergência.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
