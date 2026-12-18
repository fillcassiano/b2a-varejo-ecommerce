#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Validador do Agente 03 — Cotação (Varejo). NÃO importa o código do agente.

Confere, de forma independente:
 1) o conjunto cotado é exatamente o conjunto de sugestões do Agente 02
    (lido do relatório de reposição);
 2) a quantidade de cada linha é a do Agente 02;
 3) custo total = quantidade × preço, recalculado: preço do fornecedor
    usual = custo de produtos.csv; outro fornecedor só via cotacoes.csv;
 4) o fornecedor recomendado é o de menor custo total (empate: menor
    prazo, depois menor código), recalculado aqui;
 5) preço, prazo e chegada batem com a base;
 6) total geral do resumo = soma das linhas;
 7) a fronteira está declarada (recomenda; não fecha compra nem emite
    pedido);
 8) falha limpa: sem o relatório do Agente 02, o agente sai com código 2.

Uso: python3 validacao/validar_agente_03.py [--dados PASTA]
Sai com 0 se tudo confere; 1 listando as divergências.
Somente biblioteca padrão do Python 3.
"""

import argparse
import csv
import re
import subprocess
import sys
from datetime import date, timedelta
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


def parse_moeda(texto):
    t = texto.replace("**", "").replace("R$", "").strip()
    return float(t.replace(".", "").replace(",", "."))


def parse_data(texto):
    d, m, a = (int(p) for p in texto.strip().split("/"))
    return date(a, m, d)


def main():
    base = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="Validador do Agente 03 — Cotação")
    parser.add_argument("--dados", default=str(base / "dados"))
    parser.add_argument("--relatorio", default=str(base / "agentes" / "saidas" / "relatorio_cotacao.md"))
    parser.add_argument("--reposicao", default=str(base / "agentes" / "saidas" / "relatorio_reposicao.md"))
    args = parser.parse_args()
    dados = Path(args.dados)
    produtos = {l["sku"]: l for l in ler_csv(
        dados / "produtos.csv", ["sku", "custo", "fornecedor_id"])}
    fornecedores = {l["fornecedor_id"]: l for l in ler_csv(
        dados / "fornecedores.csv",
        ["fornecedor_id", "nome", "prazo_prometido_dias", "pedido_minimo_reais"])}
    cotacoes = {}
    arq_cot = dados / "cotacoes.csv"
    if arq_cot.exists():
        for l in ler_csv(arq_cot, ["sku", "fornecedor_id", "preco_unitario", "prazo_dias"]):
            cotacoes.setdefault(l["sku"], {})[l["fornecedor_id"]] = {
                "preco": float(l["preco_unitario"].replace(",", ".")),
                "prazo": int(l["prazo_dias"])}

    texto_rep = Path(args.reposicao).read_text(encoding="utf-8")
    referencia = parse_data(re.search(
        r"Data de referência: (\d{2}/\d{2}/\d{4})", texto_rep).group(1))
    bloco_rep = texto_rep.split("## Sugestões de compra", 1)[1].split("\n## ", 1)[0]
    sugerido = {}
    for linha in bloco_rep.splitlines():
        if not linha.startswith("|") or linha.startswith("|---") or "SKU" in linha:
            continue
        c = [x.strip() for x in linha.strip("|").split("|")]
        if len(c) < 11 or not c[0]:
            continue
        sugerido[c[0]] = {"qtd": int(c[7].replace("*", "").split()[0].replace(".", "")),
                          "urg": c[2],
                          "fid": re.search(r"\((F\d+)\)\s*$", c[8]).group(1)}

    texto = Path(args.relatorio).read_text(encoding="utf-8")
    ok("## Mapa de cotação" in texto, "relatório tem a seção 'Mapa de cotação'")
    bloco = texto.split("## Mapa de cotação", 1)[1].split("\n## ", 1)[0]
    cotados = {}
    for linha in bloco.splitlines():
        if not linha.startswith("|") or linha.startswith("|---") or "SKU" in linha:
            continue
        c = [x.strip() for x in linha.strip("|").split("|")]
        if len(c) < 12 or not c[0]:
            continue
        cotados[c[0]] = {"urg": c[2],
                         "qtd": int(c[3].split()[0].replace(".", "")),
                         "fid": re.search(r"\((F\d+)\)\s*$", c[4]).group(1),
                         "preco": parse_moeda(c[5]), "total": parse_moeda(c[6]),
                         "prazo": int(c[7].replace("dias", "").strip()),
                         "chegada": parse_data(c[8])}
    ok(set(cotados) == set(sugerido),
       f"conjunto cotado == sugestões do Agente 02 ({len(cotados)} itens)")
    for sku, c in cotados.items():
        if sku not in sugerido:
            continue
        ok(c["qtd"] == sugerido[sku]["qtd"] and c["urg"] == sugerido[sku]["urg"],
           f"{sku}: quantidade e urgência iguais às do Agente 02")
        # Recalcula as opções e a recomendação.
        usual = produtos[sku]["fornecedor_id"]
        opcoes = {}
        cot = cotacoes.get(sku, {})
        if usual in cot:
            opcoes[usual] = (cot[usual]["preco"], cot[usual]["prazo"])
        else:
            opcoes[usual] = (float(produtos[sku]["custo"].replace(",", ".")),
                             int(fornecedores[usual]["prazo_prometido_dias"]))
        for fid, cc in cot.items():
            if fid != usual:
                opcoes[fid] = (cc["preco"], cc["prazo"])
        ordenadas = sorted(
            ((round(c["qtd"] * p, 2), pr, fid) for fid, (p, pr) in opcoes.items()))
        total_esp, prazo_esp, fid_esp = ordenadas[0]
        ok(c["fid"] == fid_esp and abs(c["total"] - total_esp) < 0.011
           and c["prazo"] == prazo_esp,
           f"{sku}: recomendado {c['fid']} total {c['total']} == menor custo "
           f"recalculado {fid_esp} {total_esp}")
        preco_esp = opcoes[c["fid"]][0]
        ok(abs(c["preco"] - preco_esp) < 0.011,
           f"{sku}: preço {c['preco']} == base {preco_esp} (nada inventado)")
        ok(c["chegada"] == referencia + timedelta(days=c["prazo"]),
           f"{sku}: chegada == referência + prazo")
    total = round(sum(c["total"] for c in cotados.values()), 2)
    m = re.search(r"custo total recomendado R\$ ([\d.,]+)", texto)
    ok(m is not None and abs(parse_moeda(m.group(1)) - total) < 0.011,
       f"total geral {total} == resumo do relatório")
    ok("não fecha compra" in texto and "não emite pedido" in texto,
       "fronteira declarada (recomenda; não fecha compra nem emite pedido)")

    agente = base / "agentes" / "agente_03_cotacao.py"
    proc = subprocess.run([sys.executable, str(agente), "--dados", str(dados),
                           "--reposicao", str(base / "agentes" / "saidas"
                                              / "inexistente.md"),
                           "--saida", "/tmp/__val03_q.md"],
                          capture_output=True, text=True)
    ok(proc.returncode == 2,
       "falha limpa: sem relatório do Agente 02 -> exit 2")

    if ERROS:
        print(f"\nDIVERGÊNCIAS: {len(ERROS)}")
        return 1
    print("\nVALIDAÇÃO OK: nenhuma divergência.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
