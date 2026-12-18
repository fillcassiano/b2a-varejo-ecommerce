#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Validador do Agente 04 — Pedidos de Compra (Varejo). NÃO importa o código
do agente.

Confere, de forma independente:
 1) todo SKU da cotação tem decisão no arquivo de aprovação e só os
    APROVADOS aparecem nos pedidos; RECUSADOS aparecem na seção própria;
 2) quantidade aprovada = quantidade_aprovada do arquivo (ou a cotada,
    quando vazia); o destaque "≠ cotada" aparece exatamente nesses casos;
 3) preço, prazo e chegada de cada linha são os da cotação (a aprovação
    nunca muda preço/fornecedor/prazo);
 4) custo da linha = quantidade aprovada × preço; total do pedido = soma
    das linhas; total geral = soma dos pedidos;
 5) pedidos agrupados por fornecedor e numerados PC-<ano>-NNN em ordem
    crescente de fornecedor_id;
 6) falha limpa: sem o arquivo de aprovação, o agente sai com código 2 e
    não gera relatório (sem aprovação humana não há pedido).

Uso: python3 validacao/validar_agente_04.py [--dados PASTA]
Sai com 0 se tudo confere; 1 listando as divergências.
Somente biblioteca padrão do Python 3.
"""

import argparse
import csv
import re
import subprocess
import sys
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


def parse_moeda(texto):
    t = texto.replace("**", "").replace("R$", "").strip()
    return float(t.replace(".", "").replace(",", "."))


def parse_data(texto):
    d, m, a = (int(p) for p in texto.strip().split("/"))
    return date(a, m, d)


def main():
    base = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="Validador do Agente 04 — Pedidos")
    parser.add_argument("--dados", default=str(base / "dados"))
    parser.add_argument("--relatorio", default=str(base / "agentes" / "saidas" / "relatorio_pedidos.md"))
    parser.add_argument("--cotacao", default=str(base / "agentes" / "saidas" / "relatorio_cotacao.md"))
    args = parser.parse_args()
    dados = Path(args.dados)

    texto_cot = Path(args.cotacao).read_text(encoding="utf-8")
    referencia = parse_data(re.search(
        r"Data de referência: (\d{2}/\d{2}/\d{4})", texto_cot).group(1))
    bloco = texto_cot.split("## Mapa de cotação", 1)[1].split("\n## ", 1)[0]
    cotacao = {}
    for linha in bloco.splitlines():
        if not linha.startswith("|") or linha.startswith("|---") or "SKU" in linha:
            continue
        c = [x.strip() for x in linha.strip("|").split("|")]
        if len(c) < 12 or not c[0]:
            continue
        cotacao[c[0]] = {"qtd": int(c[3].split()[0].replace(".", "")),
                         "fid": re.search(r"\((F\d+)\)\s*$", c[4]).group(1),
                         "preco": parse_moeda(c[5]),
                         "prazo": int(c[7].replace("dias", "").strip()),
                         "chegada": parse_data(c[8])}
    aprovacao = {}
    for l in ler_csv(dados / "aprovacao_cotacao.csv",
                     ["sku", "decisao", "quantidade_aprovada", "observacao"]):
        aprovacao[l["sku"]] = {
            "decisao": l["decisao"].strip().upper(),
            "qtd": int(l["quantidade_aprovada"]) if (l["quantidade_aprovada"] or "").strip() else None}
    ok(set(aprovacao) == set(cotacao),
       "arquivo de aprovação cobre exatamente os SKUs da cotação")

    texto = Path(args.relatorio).read_text(encoding="utf-8")
    # Pedidos: blocos "### PC-AAAA-NNN — Nome (FXX)".
    blocos = re.split(r"^### ", texto, flags=re.M)[1:]
    pedidos = []
    for b in blocos:
        cab = b.splitlines()[0]
        m = re.match(r"(PC-\d{4}-\d{3}) — .* \((F\d+)\)", cab)
        if not m:
            continue
        itens = {}
        for linha in b.splitlines():
            if not linha.startswith("|") or linha.startswith("|---") or "SKU" in linha:
                continue
            c = [x.strip() for x in linha.strip("|").split("|")]
            if len(c) < 8 or not c[0]:
                continue
            itens[c[0]] = {
                "qtd_cotada": int(c[2].split()[0].replace(".", "")),
                "qtd_aprovada": int(c[3].split()[0].replace(".", "")),
                "diferente": "≠ cotada" in c[3],
                "preco": parse_moeda(c[4]), "linha": parse_moeda(c[5]),
                "prazo": int(c[6].replace("dias", "").strip()),
                "chegada": parse_data(c[7])}
        total = parse_moeda(re.search(r"Total do pedido: \*\*(R\$ [\d.,]+)\*\*", b).group(1))
        pedidos.append({"numero": m.group(1), "fid": m.group(2),
                        "itens": itens, "total": total})
    esperados_fids = sorted({cotacao[s]["fid"] for s in cotacao
                             if aprovacao[s]["decisao"] == "APROVADO"})
    ok([p["fid"] for p in pedidos] == esperados_fids,
       f"pedidos por fornecedor em ordem crescente: {[p['fid'] for p in pedidos]}")
    ok([p["numero"] for p in pedidos]
       == [f"PC-{referencia.year}-{i:03d}" for i in range(1, len(pedidos) + 1)],
       "numeração PC-<ano>-NNN sequencial")
    for p in pedidos:
        soma = round(sum(i["linha"] for i in p["itens"].values()), 2)
        ok(abs(soma - p["total"]) < 0.011,
           f"{p['numero']}: total {p['total']} == soma das linhas {soma}")
        for sku, i in p["itens"].items():
            c = cotacao[sku]
            qtd_esp = aprovacao[sku]["qtd"] if aprovacao[sku]["qtd"] is not None else c["qtd"]
            ok(aprovacao[sku]["decisao"] == "APROVADO",
               f"{sku}: está em pedido e estava APROVADO")
            ok(i["qtd_cotada"] == c["qtd"] and i["qtd_aprovada"] == qtd_esp,
               f"{sku}: qtd cotada/aprovada == cotação e arquivo de aprovação")
            ok(i["diferente"] == (qtd_esp != c["qtd"]),
               f"{sku}: destaque '≠ cotada' correto")
            ok(abs(i["preco"] - c["preco"]) < 0.011 and i["prazo"] == c["prazo"]
               and i["chegada"] == c["chegada"],
               f"{sku}: preço/prazo/chegada idênticos aos da cotação")
            ok(abs(i["linha"] - round(qtd_esp * c["preco"], 2)) < 0.011,
               f"{sku}: custo da linha == qtd aprovada × preço")
    nos_pedidos = {s for p in pedidos for s in p["itens"]}
    esp_aprovados = {s for s in cotacao if aprovacao[s]["decisao"] == "APROVADO"}
    ok(nos_pedidos == esp_aprovados,
       f"itens nos pedidos == aprovados ({len(nos_pedidos)})")
    recusados_esp = {s for s in cotacao if aprovacao[s]["decisao"] == "RECUSADO"}
    if recusados_esp:
        bloco_r = texto.split("## Itens recusados", 1)[1] if "## Itens recusados" in texto else ""
        obt_r = {l.strip("|").split("|")[0].strip() for l in bloco_r.splitlines()
                 if l.startswith("|") and not l.startswith("|---") and "SKU" not in l}
        ok(obt_r == recusados_esp,
           f"seção de recusados == {sorted(recusados_esp)}")
    total_geral = round(sum(p["total"] for p in pedidos), 2)
    m = re.search(r"total geral (R\$ [\d.,]+)", texto)
    ok(m is not None and abs(parse_moeda(m.group(1)) - total_geral) < 0.011,
       f"total geral {total_geral} == resumo do relatório")
    ok("Nenhum pedido foi enviado" in texto,
       "fronteira declarada (rascunho; envio é ação humana)")

    agente = base / "agentes" / "agente_04_pedidos.py"
    saida_q = "/tmp/__val04_q.md"
    proc = subprocess.run([sys.executable, str(agente), "--dados", str(dados),
                           "--aprovacao", str(dados / "aprovacao_inexistente.csv"),
                           "--saida", saida_q], capture_output=True, text=True)
    ok(proc.returncode == 2 and not Path(saida_q).exists(),
       "falha limpa: sem arquivo de aprovação -> exit 2, sem relatório")

    if ERROS:
        print(f"\nDIVERGÊNCIAS: {len(ERROS)}")
        return 1
    print("\nVALIDAÇÃO OK: nenhuma divergência.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
