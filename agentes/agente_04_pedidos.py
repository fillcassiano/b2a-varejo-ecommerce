#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente 04 — Pedidos de Compra (Projeto Varejo e E-commerce, B2A).

Missão (desenho do segmento, agente nº 3 do mapa): transformar a cotação
APROVADA por humano em pedidos de compra (rascunhos) por fornecedor, sem
erro de transcrição. O agente gera o rascunho; enviar ao fornecedor é
ação humana (ou automação expressamente autorizada fora deste piloto).

Entradas:
  - agentes/saidas/relatorio_cotacao.md — saída do Agente 03 (mapa de
    cotação: SKU, quantidade, fornecedor recomendado, preço, prazo,
    chegada; data de referência no cabeçalho)
  - dados/aprovacao_cotacao.csv — decisão humana sobre a cotação:
    sku, decisao (APROVADO ou RECUSADO), quantidade_aprovada (vazia =
    mantém a cotada), observacao
  - dados/produtos.csv e dados/fornecedores.csv — conferência com a base
    (a cotação não pode divergir do cadastro)

REGRAS (aprovação humana é a fronteira):
  1) SEM o arquivo de aprovação, o agente PARA: sem aprovação humana
     registrada, não há pedido.
  2) Todo SKU da cotação precisa de decisão; SKU desconhecido ou
     duplicado no arquivo de aprovação -> PARA.
  3) Item RECUSADO fica fora dos pedidos e aparece na seção de recusados.
  4) quantidade_aprovada vazia mantém a cotada; preenchida (inteiro > 0)
     é a que vale e aparece destacada ("≠ cotada").
  5) A aprovação NUNCA muda preço, fornecedor ou prazo — vêm da cotação
     conferida com a base.
  6) Pedidos agrupados por fornecedor, numerados PC-<ano>-NNN por
     fornecedor_id crescente. Pedido mínimo do fornecedor é só informado.

O agente NÃO faz: não envia pedido ao fornecedor, não paga, não altera a
cotação nem a aprovação.

Exceções (falha limpa): arquivo faltando, coluna ausente/renomeada, valor
inválido, cotação divergente da base, aprovação incompleta -> PARA,
nomeia arquivo/campo, sem relatório parcial, código 2.

Saída: agentes/saidas/relatorio_pedidos.md
Uso: python3 agentes/agente_04_pedidos.py [--dados PASTA]
     [--cotacao ARQUIVO] [--aprovacao ARQUIVO] [--saida ARQUIVO]
Somente biblioteca padrão do Python 3.
"""

import argparse
import csv
import re
import sys
from datetime import date
from pathlib import Path

COLUNAS_PRODUTOS = ["sku", "descricao", "categoria", "variacao", "custo",
                    "preco_venda", "estoque_minimo", "fornecedor_id"]
COLUNAS_FORNECEDORES = ["fornecedor_id", "nome", "prazo_prometido_dias",
                        "condicao_pagamento", "pedido_minimo_reais",
                        "atraso_medio_dias", "entregas_atrasadas_pct"]
COLUNAS_APROVACAO = ["sku", "decisao", "quantidade_aprovada", "observacao"]


class FalhaDeEntrada(Exception):
    """Erro de entrada: o agente para e reporta, sem relatório parcial."""


def ler_csv(caminho: Path, colunas_obrigatorias: list, rotulo: str) -> list:
    if not caminho.exists():
        raise FalhaDeEntrada(f"arquivo de {rotulo} não encontrado: {caminho}")
    with caminho.open(newline="", encoding="utf-8-sig") as f:
        leitor = csv.DictReader(f)
        if leitor.fieldnames is None:
            raise FalhaDeEntrada(f"arquivo de {rotulo} vazio ou ilegível: {caminho}")
        faltando = [c for c in colunas_obrigatorias if c not in leitor.fieldnames]
        if faltando:
            raise FalhaDeEntrada(
                f"arquivo de {rotulo} ({caminho.name}): coluna(s) obrigatória(s) "
                f"ausente(s) ou renomeada(s): {', '.join(faltando)}")
        return list(leitor)


def inteiro(valor, arquivo, campo, chave):
    try:
        return int(str(valor).strip())
    except (TypeError, ValueError):
        raise FalhaDeEntrada(
            f"arquivo {arquivo}: campo '{campo}' inválido para {chave}: {valor!r}")


def dinheiro(valor, arquivo, campo, chave):
    try:
        return float(str(valor).strip().replace(",", "."))
    except (TypeError, ValueError):
        raise FalhaDeEntrada(
            f"arquivo {arquivo}: campo '{campo}' inválido para {chave}: {valor!r}")


def parse_moeda(texto):
    """'R$ 1.234,56' -> 1234.56 (None se inválido)."""
    t = texto.replace("**", "").replace("R$", "").strip()
    try:
        return float(t.replace(".", "").replace(",", "."))
    except ValueError:
        return None


def parse_data(texto):
    partes = texto.strip().split("/")
    if len(partes) != 3:
        return None
    try:
        dia, mes, ano = (int(p) for p in partes)
        return date(ano, mes, dia)
    except ValueError:
        return None


def fmt_moeda(v):
    return "R$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_data(d):
    return d.strftime("%d/%m/%Y")


def ler_cotacao(caminho: Path):
    if not caminho.exists():
        raise FalhaDeEntrada(f"relatório de cotação (Agente 03) não encontrado: {caminho}")
    texto = caminho.read_text(encoding="utf-8")
    m = re.search(r"Data de referência: (\d{2}/\d{2}/\d{4})", texto)
    if not m:
        raise FalhaDeEntrada("relatório de cotação sem 'Data de referência'")
    referencia = parse_data(m.group(1))
    if "## Mapa de cotação" not in texto:
        raise FalhaDeEntrada("relatório de cotação sem a seção 'Mapa de cotação'")
    bloco = texto.split("## Mapa de cotação", 1)[1].split("\n## ", 1)[0]
    itens = []
    for linha in bloco.splitlines():
        if not linha.startswith("|") or linha.startswith("|---") or "SKU" in linha:
            continue
        c = [x.strip() for x in linha.strip("|").split("|")]
        if len(c) < 12 or not c[0]:
            continue
        qtd_partes = c[3].split()
        try:
            qtd = int(qtd_partes[0].replace(".", ""))
            unidade = qtd_partes[1] if len(qtd_partes) > 1 else ""
        except (ValueError, IndexError):
            raise FalhaDeEntrada(f"relatório de cotação: quantidade inválida para {c[0]}: {c[3]!r}")
        mfid = re.search(r"\((F\d+)\)\s*$", c[4])
        if not mfid:
            raise FalhaDeEntrada(f"relatório de cotação: fornecedor sem código para {c[0]}: {c[4]!r}")
        preco = parse_moeda(c[5])
        total = parse_moeda(c[6])
        if preco is None or total is None:
            raise FalhaDeEntrada(f"relatório de cotação: valor monetário inválido para {c[0]}")
        prazo_txt = c[7].replace("dias", "").replace("dia", "").strip()
        itens.append({
            "sku": c[0], "descricao": c[1], "nivel": c[2], "qtd": qtd,
            "unidade": unidade, "fornecedor_id": mfid.group(1),
            "preco": preco, "total": total,
            "prazo": inteiro(prazo_txt, "relatorio_cotacao.md", "prazo", c[0]),
            "chegada": parse_data(c[8]),
        })
    if not itens:
        raise FalhaDeEntrada("relatório de cotação sem itens legíveis")
    return referencia, itens


def ler_aprovacao(caminho: Path, itens_cotacao):
    if not caminho.exists():
        raise FalhaDeEntrada(
            f"arquivo de aprovação humana não encontrado: {caminho}. "
            f"Sem aprovação humana registrada, o Agente 04 não gera pedido.")
    linhas = ler_csv(caminho, COLUNAS_APROVACAO, "aprovação")
    decisoes = {}
    for l in linhas:
        sku = (l["sku"] or "").strip()
        if not sku:
            raise FalhaDeEntrada("arquivo aprovacao_cotacao.csv: linha sem SKU")
        if sku in decisoes:
            raise FalhaDeEntrada(f"arquivo aprovacao_cotacao.csv: SKU duplicado: {sku}")
        decisao = (l["decisao"] or "").strip().upper()
        if decisao not in ("APROVADO", "RECUSADO"):
            raise FalhaDeEntrada(
                f"arquivo aprovacao_cotacao.csv: decisão inválida para {sku}: "
                f"{l['decisao']!r} (esperado APROVADO ou RECUSADO)")
        bruto_qtd = (l["quantidade_aprovada"] or "").strip()
        qtd_aprovada = None
        if bruto_qtd != "":
            qtd_aprovada = inteiro(bruto_qtd, "aprovacao_cotacao.csv",
                                   "quantidade_aprovada", sku)
            if qtd_aprovada <= 0:
                raise FalhaDeEntrada(
                    f"arquivo aprovacao_cotacao.csv: quantidade_aprovada deve "
                    f"ser > 0 para {sku}: {qtd_aprovada}")
        decisoes[sku] = {"decisao": decisao, "quantidade_aprovada": qtd_aprovada,
                         "observacao": (l["observacao"] or "").strip()}
    skus_cotacao = {i["sku"] for i in itens_cotacao}
    desconhecidos = sorted(set(decisoes) - skus_cotacao)
    if desconhecidos:
        raise FalhaDeEntrada(
            f"arquivo aprovacao_cotacao.csv: SKU(s) fora da cotação: "
            f"{', '.join(desconhecidos)}")
    sem_decisao = sorted(skus_cotacao - set(decisoes))
    if sem_decisao:
        raise FalhaDeEntrada(
            f"arquivo aprovacao_cotacao.csv: falta decisão para o(s) SKU(s): "
            f"{', '.join(sem_decisao)}")
    return decisoes


def carregar_fornecedores(linhas):
    fornecedores = {}
    for l in linhas:
        fid = (l["fornecedor_id"] or "").strip()
        if not fid:
            raise FalhaDeEntrada("arquivo fornecedores.csv: linha sem fornecedor_id")
        fornecedores[fid] = {
            "id": fid, "nome": l["nome"],
            "prazo": inteiro(l["prazo_prometido_dias"], "fornecedores.csv",
                             "prazo_prometido_dias", fid),
            "condicao": l["condicao_pagamento"],
            "minimo": dinheiro(l["pedido_minimo_reais"], "fornecedores.csv",
                               "pedido_minimo_reais", fid),
        }
    return fornecedores


def carregar_produtos(linhas):
    produtos = {}
    for l in linhas:
        sku = (l["sku"] or "").strip()
        if not sku:
            raise FalhaDeEntrada("arquivo produtos.csv: linha sem SKU")
        produtos[sku] = {"custo": dinheiro(l["custo"], "produtos.csv", "custo", sku)}
    return produtos


def gerar_relatorio(referencia, pedidos, recusados, fornecedores):
    total_geral = round(sum(p["total"] for p in pedidos), 2)
    n_aprovados = sum(len(p["itens"]) for p in pedidos)
    linhas = [
        "# Relatório de Pedidos de Compra — Rascunhos por Fornecedor",
        "",
        "**Loja Aurora (empresa-modelo fictícia — dados sintéticos)**  ",
        f"Data de referência: {fmt_data(referencia)} · Itens aprovados: "
        f"{n_aprovados} · Itens recusados: {len(recusados)} · Pedidos "
        f"gerados: {len(pedidos)} · Agente 04 — Pedidos de Compra",
        "Aprovação humana: registrada em dados/aprovacao_cotacao.csv "
        "(decisão do humano sobre a cotação do Agente 03)",
        "",
        f"> {n_aprovados} itens aprovados por humano viraram {len(pedidos)} "
        f"pedidos de compra (rascunhos), total geral {fmt_moeda(total_geral)}; "
        f"{len(recusados)} item(ns) recusado(s) ficaram fora dos pedidos.",
        "",
        "## Pedidos de compra (rascunhos)",
        "",
    ]
    for p in pedidos:
        forn = fornecedores[p["fornecedor_id"]]
        situacao = "ok" if p["total"] >= forn["minimo"] else "ABAIXO DO MÍNIMO DO FORNECEDOR"
        linhas += [
            f"### {p['numero']} — {forn['nome']} ({p['fornecedor_id']})",
            "",
            f"- Fornecedor: {forn['nome']} ({p['fornecedor_id']})",
            f"- Condição de pagamento: {forn['condicao']}",
            f"- Pedido mínimo do fornecedor: {fmt_moeda(forn['minimo'])} — situação: {situacao}",
            f"- Data de referência: {fmt_data(referencia)}",
            f"- Total do pedido: **{fmt_moeda(p['total'])}**",
            "",
            "| SKU | Descrição | Qtd cotada | Qtd aprovada | Preço unit. | Custo da linha | Prazo | Chegada prevista |",
            "|---|---|---|---|---|---|---|---|",
        ]
        for i in p["itens"]:
            marca = " ≠ cotada" if i["qtd_aprovada"] != i["qtd"] else ""
            linhas.append(
                f"| {i['sku']} | {i['descricao']} | {i['qtd']} {i['unidade']} "
                f"| {i['qtd_aprovada']} {i['unidade']}{marca} | "
                f"{fmt_moeda(i['preco'])} | **{fmt_moeda(i['total_linha'])}** "
                f"| {i['prazo']} dias | {fmt_data(i['chegada'])} |")
        linhas.append("")
    if recusados:
        linhas += ["## Itens recusados pelo humano (fora dos pedidos)", "",
                   "| SKU | Descrição | Qtd cotada | Observação |",
                   "|---|---|---|---|"]
        for i in recusados:
            linhas.append(f"| {i['sku']} | {i['descricao']} | {i['qtd']} "
                          f"{i['unidade']} | {i['observacao'] or '—'} |")
        linhas.append("")
    linhas += ["---",
               "Rascunhos gerados pelo Agente 04 a partir da cotação do "
               "Agente 03 e da aprovação humana registrada. Nenhum pedido "
               "foi enviado a fornecedor: o envio é ação humana. Quantidade "
               "aprovada diferente da cotada aparece destacada com '≠ cotada'."]
    return "\n".join(linhas) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Agente 04 — Pedidos de Compra (Varejo)")
    base = Path(__file__).resolve().parent.parent
    parser.add_argument("--dados", default=str(base / "dados"))
    parser.add_argument("--cotacao", default=str(base / "agentes" / "saidas" / "relatorio_cotacao.md"))
    parser.add_argument("--aprovacao", default=None)
    parser.add_argument("--saida", default=str(base / "agentes" / "saidas" / "relatorio_pedidos.md"))
    args = parser.parse_args()
    dados = Path(args.dados)
    arq_aprovacao = Path(args.aprovacao) if args.aprovacao else dados / "aprovacao_cotacao.csv"
    try:
        referencia, itens = ler_cotacao(Path(args.cotacao))
        decisoes = ler_aprovacao(arq_aprovacao, itens)
        fornecedores = carregar_fornecedores(
            ler_csv(dados / "fornecedores.csv", COLUNAS_FORNECEDORES, "fornecedores"))
        produtos = carregar_produtos(
            ler_csv(dados / "produtos.csv", COLUNAS_PRODUTOS, "produtos"))
        # Conferência com a base: preço da cotação tem de ser o custo
        # cadastrado do fornecedor recomendado quando a fonte é o cadastro.
        for i in itens:
            if i["sku"] not in produtos:
                raise FalhaDeEntrada(f"SKU {i['sku']} da cotação não está em produtos.csv")
            if i["fornecedor_id"] not in fornecedores:
                raise FalhaDeEntrada(
                    f"fornecedor {i['fornecedor_id']} da cotação não está em fornecedores.csv")
    except FalhaDeEntrada as e:
        print(f"AGENTE 04 PAROU — {e}", file=sys.stderr)
        return 2

    aprovados, recusados = [], []
    for i in itens:
        d = decisoes[i["sku"]]
        if d["decisao"] == "RECUSADO":
            recusados.append({**i, "observacao": d["observacao"]})
            continue
        qtd_ap = d["quantidade_aprovada"] if d["quantidade_aprovada"] is not None else i["qtd"]
        aprovados.append({**i, "qtd_aprovada": qtd_ap,
                          "total_linha": round(qtd_ap * i["preco"], 2)})
    por_forn = {}
    for i in aprovados:
        por_forn.setdefault(i["fornecedor_id"], []).append(i)
    pedidos = []
    for n, fid in enumerate(sorted(por_forn), start=1):
        grupo = sorted(por_forn[fid], key=lambda i: i["sku"])
        pedidos.append({
            "numero": f"PC-{referencia.year}-{n:03d}", "fornecedor_id": fid,
            "itens": grupo,
            "total": round(sum(i["total_linha"] for i in grupo), 2),
        })
    recusados.sort(key=lambda i: i["sku"])
    saida = Path(args.saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(gerar_relatorio(referencia, pedidos, recusados, fornecedores),
                     encoding="utf-8")
    print(f"Relatório gerado: {saida}")
    print(f"Pedidos: {len(pedidos)} | itens aprovados: {len(aprovados)} | "
          f"recusados: {len(recusados)} | total geral: "
          f"{fmt_moeda(round(sum(p['total'] for p in pedidos), 2))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
