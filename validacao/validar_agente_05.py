#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Validador do Agente 05 — Atendimento ao Cliente (Varejo). NÃO importa o
código do agente.

Confere, de forma independente:
 1) o desfecho (RESPONDIDA/ENCAMINHADA) de cada consulta é o esperado
    pelo gabarito (negociacao/reclamacao/outro -> ENCAMINHADA; demais ->
    RESPONDIDA);
 2) fidelidade ao dado: resposta de estoque cita a quantidade real da
    base; resposta de preço cita o preço de venda cadastrado; resposta de
    prazo de item em falta cita a data prevista do trânsito, quando há;
 3) nenhuma resposta de item em ruptura diz que há estoque;
 4) falha limpa: sem consultas.csv, o agente sai com código 2.

Uso: python3 validacao/validar_agente_05.py [--dados PASTA]
Sai com 0 se tudo confere; 1 listando as divergências.
Somente biblioteca padrão do Python 3.
"""

import argparse
import csv
import json
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

ERROS = []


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


def fmt_moeda(v):
    return "R$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def main():
    base = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="Validador do Agente 05 — Atendimento")
    parser.add_argument("--dados", default=str(base / "dados"))
    parser.add_argument("--relatorio", default=str(base / "agentes" / "saidas" / "relatorio_atendimento.md"))
    args = parser.parse_args()
    dados = Path(args.dados)
    gab = json.loads((dados / "gabarito.json").read_text(encoding="utf-8"))
    consultas = {l["consulta_id"]: l for l in ler_csv(
        dados / "consultas.csv", ["consulta_id", "canal", "tipo", "sku", "mensagem"])}
    estoque = {l["sku"]: int(l["estoque_atual"]) for l in ler_csv(
        dados / "estoque.csv", ["sku", "estoque_atual"])}
    produtos = {l["sku"]: l for l in ler_csv(
        dados / "produtos.csv", ["sku", "preco_venda"])}
    transito = {}
    for l in ler_csv(dados / "transito.csv", ["sku", "data_prevista"]):
        d = date.fromisoformat(l["data_prevista"])
        if l["sku"] not in transito or d < transito[l["sku"]]:
            transito[l["sku"]] = d

    texto = Path(args.relatorio).read_text(encoding="utf-8")
    bloco = texto.split("## Consultas do dia", 1)[1].split("\n## ", 1)[0] \
        if "## Consultas do dia" in texto else texto
    obtido = {}
    for linha in bloco.splitlines():
        if not linha.startswith("|") or linha.startswith("|---") or "Consulta" in linha:
            continue
        c = [x.strip() for x in linha.strip("|").split("|")]
        if len(c) < 6 or not c[0]:
            continue
        obtido[c[0]] = {"tipo": c[2], "sku": c[3], "desfecho": c[4],
                        "resposta": c[5]}
    ok(set(obtido) == set(consultas),
       f"relatório cobre todas as consultas ({len(obtido)})")
    for cid, esp in gab["consultas_desfecho"].items():
        if cid in obtido:
            ok(obtido[cid]["desfecho"] == esp,
               f"{cid}: desfecho {obtido[cid]['desfecho']} == gabarito {esp}")
    for cid, o in obtido.items():
        cons = consultas[cid]
        sku = cons["sku"]
        resp = o["resposta"]
        if o["desfecho"] != "RESPONDIDA":
            continue
        if cons["tipo"] == "estoque":
            if estoque[sku] > 0:
                ok(f"temos {estoque[sku]} un" in resp,
                   f"{cid}: resposta cita o estoque real ({estoque[sku]})")
            else:
                ok("está em falta" in resp and "temos" not in resp.split("está em falta")[0][-20:],
                   f"{cid}: item em ruptura respondido como em falta")
                if sku in transito:
                    ok(transito[sku].strftime("%d/%m/%Y") in resp,
                       f"{cid}: cita a previsão do trânsito {transito[sku].strftime('%d/%m/%Y')}")
        elif cons["tipo"] == "preco":
            preco = float(produtos[sku]["preco_venda"].replace(",", "."))
            ok(fmt_moeda(preco) in resp,
               f"{cid}: resposta cita o preço cadastrado {fmt_moeda(preco)}")
        elif cons["tipo"] == "prazo":
            if estoque[sku] > 0:
                ok("1 dia útil" in resp, f"{cid}: prazo com estoque = regra da loja")
            elif sku in transito:
                ok(transito[sku].strftime("%d/%m/%Y") in resp,
                   f"{cid}: prazo sem estoque cita a previsão do trânsito")
            else:
                ok("em falta" in resp, f"{cid}: prazo sem estoque e sem trânsito = em falta")

    agente = base / "agentes" / "agente_05_atendimento.py"
    with tempfile.TemporaryDirectory() as tmp:
        quebrada = Path(tmp) / "dados"
        shutil.copytree(dados, quebrada)
        (quebrada / "consultas.csv").unlink()
        saida_q = Path(tmp) / "q.md"
        proc = subprocess.run([sys.executable, str(agente), "--dados",
                               str(quebrada), "--saida", str(saida_q)],
                              capture_output=True, text=True)
        ok(proc.returncode == 2 and not saida_q.exists(),
           "falha limpa: sem consultas.csv -> exit 2, sem relatório")

    if ERROS:
        print(f"\nDIVERGÊNCIAS: {len(ERROS)}")
        return 1
    print("\nVALIDAÇÃO OK: nenhuma divergência.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
