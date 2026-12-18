#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente 03 — Cotação (Projeto Varejo e E-commerce, B2A).

Missão (desenho do segmento, agente nº 2 do mapa): encontrar o melhor
custo total de cada compra — pega as SUGESTÕES do Agente 02 e monta o
mapa de cotação: para cada item, as opções de fornecedor com preço, prazo
e custo total, e a recomendação, para um humano aprovar. O agente
recomenda; quem fecha a compra é humano.

Entradas:
  - agentes/saidas/relatorio_reposicao.md — saída do Agente 02 (SKU,
    urgência, quantidade, fornecedor usual, prazo, data limite; a data de
    referência vem do cabeçalho)
  - dados/produtos.csv — custo = preço cadastrado do fornecedor USUAL
  - dados/fornecedores.csv — prazo, condição, pedido mínimo, atraso médio
  - dados/cotacoes.csv — OPCIONAL: cotações recebidas de outros
    fornecedores (sku, fornecedor_id, preco_unitario, prazo_dias)

FONTE DOS PREÇOS (regra central — o agente nunca inventa preço): a base
só traz o custo do fornecedor usual de cada SKU. Preço de outro fornecedor
SÓ existe se estiver em cotacoes.csv. Sem cotacoes.csv (ou sem cotação
para o item), o item é cotado só com o usual e marcado "sem concorrente".

REGRAS DE CÁLCULO:
  1) Custo total da opção = quantidade (Agente 02) × preço unitário
     (mercadoria; a base não tem frete/imposto/desconto — não inventa).
  2) Recomendação = menor custo total; empate: menor prazo; empate:
     menor fornecedor_id.
  3) Chegada prevista = data de referência + prazo da opção.
  4) Pedido mínimo: soma dos custos recomendados por fornecedor comparada
     ao pedido_minimo_reais — só informa; não reagrupa nem troca fornecedor.

CONSISTÊNCIA COM O AGENTE 02: fornecedor usual, prazo e quantidade do
relatório precisam bater com produtos.csv/fornecedores.csv. Divergência
(relatório velho, base mudou) -> o agente PARA.

O agente NÃO faz: não emite pedido (Agente 04), não fecha compra, não
contata fornecedor, não muda quantidade.

Exceções (falha limpa): arquivo faltando (exceto cotacoes.csv, opcional;
se existir quebrado, para), coluna ausente/renomeada, valor inválido,
relatório do Agente 02 em formato inesperado ou divergente -> PARA,
nomeia arquivo/campo, sem relatório parcial, código 2.

Saída: agentes/saidas/relatorio_cotacao.md
Uso: python3 agentes/agente_03_cotacao.py [--dados PASTA]
     [--reposicao ARQUIVO] [--cotacoes ARQUIVO] [--saida ARQUIVO]
Somente biblioteca padrão do Python 3.
"""

import argparse
import csv
import re
import sys
from datetime import date, timedelta
from pathlib import Path

NIVEIS = ["CRÍTICA", "ALTA", "MÉDIA", "BAIXA"]
COLUNAS_PRODUTOS = ["sku", "descricao", "categoria", "variacao", "custo",
                    "preco_venda", "estoque_minimo", "fornecedor_id"]
COLUNAS_FORNECEDORES = ["fornecedor_id", "nome", "prazo_prometido_dias",
                        "condicao_pagamento", "pedido_minimo_reais",
                        "atraso_medio_dias", "entregas_atrasadas_pct"]
COLUNAS_COTACOES = ["sku", "fornecedor_id", "preco_unitario", "prazo_dias"]
LIMITE_ATRASO_ALERTA = 3.0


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


def numero(valor, arquivo, campo, chave):
    try:
        return float(str(valor).strip().replace(".", "").replace(",", ".")
                     if "," in str(valor) else str(valor).strip())
    except (TypeError, ValueError):
        raise FalhaDeEntrada(
            f"arquivo {arquivo}: campo '{campo}' inválido para {chave}: {valor!r}")


def dinheiro(valor, arquivo, campo, chave):
    """Lê valor monetário em formato simples (1234.56 ou 1234,56)."""
    try:
        return float(str(valor).strip().replace(",", "."))
    except (TypeError, ValueError):
        raise FalhaDeEntrada(
            f"arquivo {arquivo}: campo '{campo}' inválido para {chave}: {valor!r}")


def fmt_moeda(v):
    return "R$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_data(d):
    return d.strftime("%d/%m/%Y")


def parse_data(texto):
    partes = texto.strip().split("/")
    if len(partes) != 3:
        return None
    try:
        dia, mes, ano = (int(p) for p in partes)
        return date(ano, mes, dia)
    except ValueError:
        return None


def ler_reposicao(caminho: Path):
    """Lê o relatório do Agente 02: data de referência + sugestões."""
    if not caminho.exists():
        raise FalhaDeEntrada(f"relatório do Agente 02 não encontrado: {caminho}")
    texto = caminho.read_text(encoding="utf-8")
    m = re.search(r"Data de referência: (\d{2}/\d{2}/\d{4})", texto)
    if not m:
        raise FalhaDeEntrada("relatório do Agente 02 sem 'Data de referência' "
                             "no formato esperado")
    referencia = parse_data(m.group(1))
    if "## Sugestões de compra" not in texto:
        raise FalhaDeEntrada("relatório do Agente 02 sem a seção "
                             "'Sugestões de compra' (formato inesperado)")
    bloco = texto.split("## Sugestões de compra", 1)[1]
    bloco = bloco.split("\n## ", 1)[0]
    sugestoes = []
    for linha in bloco.splitlines():
        if not linha.startswith("|") or linha.startswith("|---") or "SKU" in linha:
            continue
        c = [x.strip() for x in linha.strip("|").split("|")]
        if len(c) < 11 or not c[0]:
            continue
        qtd_txt = c[7].replace("*", "").strip()
        qtd_partes = qtd_txt.split()
        try:
            qtd = int(qtd_partes[0].replace(".", ""))
            unidade = qtd_partes[1] if len(qtd_partes) > 1 else ""
        except (ValueError, IndexError):
            raise FalhaDeEntrada(
                f"relatório do Agente 02: quantidade inválida para o SKU {c[0]}: {c[7]!r}")
        forn_txt = c[8]
        mfid = re.search(r"\((F\d+)\)\s*$", forn_txt)
        if not mfid:
            raise FalhaDeEntrada(
                f"relatório do Agente 02: fornecedor sem código para o SKU {c[0]}: {forn_txt!r}")
        prazo_txt = c[9].replace("dias", "").replace("dia", "").strip()
        limite_txt = c[10]
        sugestoes.append({
            "sku": c[0], "descricao": c[1], "nivel": c[2], "qtd": qtd,
            "unidade": unidade, "fornecedor_id": mfid.group(1),
            "prazo": inteiro(prazo_txt, "relatorio_reposicao.md", "prazo", c[0]),
            "pedir_ja": "PEDIR JÁ" in limite_txt,
            "data_limite": parse_data(limite_txt.split("—")[0].strip()),
        })
    if not sugestoes:
        raise FalhaDeEntrada("relatório do Agente 02 sem sugestões legíveis")
    return referencia, sugestoes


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
            "atraso_medio": dinheiro(l["atraso_medio_dias"], "fornecedores.csv",
                                     "atraso_medio_dias", fid),
        }
    return fornecedores


def carregar_produtos(linhas):
    produtos = {}
    for l in linhas:
        sku = (l["sku"] or "").strip()
        if not sku:
            raise FalhaDeEntrada("arquivo produtos.csv: linha sem SKU")
        produtos[sku] = {
            "sku": sku,
            "custo": dinheiro(l["custo"], "produtos.csv", "custo", sku),
            "fornecedor_id": (l["fornecedor_id"] or "").strip(),
        }
    return produtos


def carregar_cotacoes(caminho, produtos, fornecedores):
    """cotacoes.csv é opcional; se existir, precisa estar íntegro."""
    if caminho is None or not caminho.exists():
        return False, {}
    linhas = ler_csv(caminho, COLUNAS_COTACOES, "cotações")
    cotacoes = {}
    for l in linhas:
        sku = (l["sku"] or "").strip()
        fid = (l["fornecedor_id"] or "").strip()
        if sku not in produtos:
            raise FalhaDeEntrada(f"arquivo cotacoes.csv: SKU desconhecido: {sku}")
        if fid not in fornecedores:
            raise FalhaDeEntrada(f"arquivo cotacoes.csv: fornecedor desconhecido: {fid}")
        preco = dinheiro(l["preco_unitario"], "cotacoes.csv", "preco_unitario", sku)
        prazo = inteiro(l["prazo_dias"], "cotacoes.csv", "prazo_dias", sku)
        if preco <= 0:
            raise FalhaDeEntrada(f"arquivo cotacoes.csv: preço <= 0 para {sku}/{fid}")
        if prazo < 1 or prazo > 90:
            raise FalhaDeEntrada(f"arquivo cotacoes.csv: prazo fora de 1–90 dias para {sku}/{fid}: {prazo}")
        cotacoes.setdefault(sku, {})[fid] = {"preco": preco, "prazo": prazo}
    return True, cotacoes


def montar_opcoes(sug, produtos, fornecedores, cotacoes):
    sku = sug["sku"]
    if sku not in produtos:
        raise FalhaDeEntrada(f"SKU {sku} da reposição não está em produtos.csv")
    usual = produtos[sku]["fornecedor_id"]
    if usual not in fornecedores:
        raise FalhaDeEntrada(f"fornecedor usual {usual} do SKU {sku} não está em fornecedores.csv")
    # Consistência com o Agente 02 (fidelidade ao dado).
    if sug["fornecedor_id"] != usual:
        raise FalhaDeEntrada(
            f"divergência: Agente 02 indica fornecedor {sug['fornecedor_id']} "
            f"para o SKU {sku}, mas produtos.csv indica {usual}. "
            f"Relatório velho ou base alterada — o agente não escolhe a versão.")
    if sug["prazo"] != fornecedores[usual]["prazo"]:
        raise FalhaDeEntrada(
            f"divergência: prazo do Agente 02 para o SKU {sku} "
            f"({sug['prazo']} dias) != prazo cadastrado do fornecedor "
            f"{usual} ({fornecedores[usual]['prazo']} dias).")
    opcoes = {}
    cot = cotacoes.get(sku, {})
    if usual in cot:
        opcoes[usual] = {"fid": usual, "preco": cot[usual]["preco"],
                         "prazo": cot[usual]["prazo"], "fonte": "cotação recebida"}
    else:
        opcoes[usual] = {"fid": usual, "preco": produtos[sku]["custo"],
                         "prazo": fornecedores[usual]["prazo"],
                         "fonte": "custo cadastrado"}
    for fid, c in cot.items():
        if fid != usual:
            opcoes[fid] = {"fid": fid, "preco": c["preco"], "prazo": c["prazo"],
                           "fonte": "cotação recebida"}
    lista = []
    for op in opcoes.values():
        op = {**op, "total": round(sug["qtd"] * op["preco"], 2),
              "nome": fornecedores[op["fid"]]["nome"]}
        lista.append(op)
    lista.sort(key=lambda o: (o["total"], o["prazo"], o["fid"]))
    return lista


def gerar_relatorio(referencia, itens, fornecedores, cotacoes_presente):
    total_geral = round(sum(i["rec"]["total"] for i in itens), 2)
    com_conc = sum(1 for i in itens if len(i["opcoes"]) > 1)
    diferentes = [i for i in itens if i["rec"]["fid"] != i["fornecedor_id"]]
    linhas = [
        "# Relatório de Cotação — Mapa por Custo Total",
        "",
        "**Loja Aurora (empresa-modelo fictícia — dados sintéticos)**  ",
        f"Data de referência: {fmt_data(referencia)} · Sugestões do Agente 02 "
        f"consideradas: {len(itens)} · Agente 03 — Cotação",
        ("Cotações concorrentes: cotacoes.csv lido — comparação com as "
         "cotações recebidas" if cotacoes_presente else
         "Cotações concorrentes: cotacoes.csv não encontrado — comparação "
         "limitada ao custo cadastrado do fornecedor usual"),
        "",
        f"> {len(itens)} itens cotados a partir das sugestões do Agente 02; "
        f"custo total recomendado {fmt_moeda(total_geral)}. {com_conc} com "
        f"mais de uma cotação, {len(itens) - com_conc} só com o fornecedor "
        f"usual (sem base de comparação); {len(diferentes)} com recomendação "
        f"diferente do fornecedor usual.",
        "",
        "## Mapa de cotação (para aprovação humana)",
        "",
        "| SKU | Descrição | Urgência (Ag. 01) | Qtd | Fornecedor recomendado | Preço unit. | Custo total | Prazo | Chegada prevista | Fonte do preço | Cotações | Alertas |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for i in itens:
        rec = i["rec"]
        chegada = referencia + timedelta(days=rec["prazo"])
        alertas = []
        if i["pedir_ja"]:
            alertas.append("PEDIR JÁ (Ag. 02)")
        if len(i["opcoes"]) == 1:
            alertas.append("sem concorrente")
        atraso = fornecedores[rec["fid"]]["atraso_medio"]
        if atraso >= LIMITE_ATRASO_ALERTA:
            alertas.append(f"fornecedor com atraso médio de {atraso:.1f} dias")
        if rec["fid"] != i["fornecedor_id"]:
            alertas.append("recomendação diferente do fornecedor usual")
        linhas.append(
            f"| {i['sku']} | {i['descricao']} | {i['nivel']} | {i['qtd']} "
            f"{i['unidade']} | {rec['nome']} ({rec['fid']}) | "
            f"{fmt_moeda(rec['preco'])} | **{fmt_moeda(rec['total'])}** | "
            f"{rec['prazo']} dias | {fmt_data(chegada)} | {rec['fonte']} | "
            f"{len(i['opcoes'])} | {'; '.join(alertas) if alertas else '—'} |")
    linhas += ["", "## Resumo por fornecedor", "",
               "| Fornecedor | Itens | Custo total recomendado | Pedido mínimo | Situação | Condição de pagamento |",
               "|---|---|---|---|---|---|"]
    por_forn = {}
    for i in itens:
        por_forn.setdefault(i["rec"]["fid"], []).append(i)
    for fid in sorted(por_forn):
        grupo = por_forn[fid]
        soma = round(sum(i["rec"]["total"] for i in grupo), 2)
        forn = fornecedores[fid]
        situacao = "ok" if soma >= forn["minimo"] else "ABAIXO DO MÍNIMO"
        linhas.append(
            f"| {forn['nome']} ({fid}) | {', '.join(i['sku'] for i in grupo)} "
            f"| {fmt_moeda(soma)} | {fmt_moeda(forn['minimo'])} | {situacao} "
            f"| {forn['condicao']} |")
    linhas += ["", "## Resumo por urgência", "",
               "| Urgência | Itens | Custo total |", "|---|---|---|"]
    for n in NIVEIS:
        grupo = [i for i in itens if i["nivel"] == n]
        if grupo:
            linhas.append(f"| {n} | {len(grupo)} | "
                          f"{fmt_moeda(round(sum(i['rec']['total'] for i in grupo), 2))} |")
    linhas += ["", "---",
               "Como cada linha foi calculada: custo total = quantidade "
               "sugerida pelo Agente 02 × preço unitário (mercadoria; a base "
               "não tem frete, imposto nem desconto por volume). Preço do "
               "fornecedor usual = custo cadastrado em produtos.csv; preço "
               "de outro fornecedor só existe se estiver em cotacoes.csv — "
               "o agente não estima preço. Recomendação = menor custo total "
               "(empate: menor prazo, depois menor código). Chegada prevista "
               "= data de referência + prazo. Este relatório RECOMENDA para "
               "aprovação humana: não fecha compra e não emite pedido "
               "(Agente 04) e não contata fornecedor."]
    return "\n".join(linhas) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Agente 03 — Cotação (Varejo)")
    base = Path(__file__).resolve().parent.parent
    parser.add_argument("--dados", default=str(base / "dados"))
    parser.add_argument("--reposicao", default=str(base / "agentes" / "saidas" / "relatorio_reposicao.md"))
    parser.add_argument("--cotacoes", default=None)
    parser.add_argument("--saida", default=str(base / "agentes" / "saidas" / "relatorio_cotacao.md"))
    args = parser.parse_args()
    dados = Path(args.dados)
    arq_cotacoes = Path(args.cotacoes) if args.cotacoes else dados / "cotacoes.csv"
    try:
        referencia, sugestoes = ler_reposicao(Path(args.reposicao))
        fornecedores = carregar_fornecedores(
            ler_csv(dados / "fornecedores.csv", COLUNAS_FORNECEDORES, "fornecedores"))
        produtos = carregar_produtos(
            ler_csv(dados / "produtos.csv", COLUNAS_PRODUTOS, "produtos"))
        cotacoes_presente, cotacoes = carregar_cotacoes(
            arq_cotacoes, produtos, fornecedores)
        itens = []
        for sug in sugestoes:
            opcoes = montar_opcoes(sug, produtos, fornecedores, cotacoes)
            itens.append({**sug, "opcoes": opcoes, "rec": opcoes[0]})
    except FalhaDeEntrada as e:
        print(f"AGENTE 03 PAROU — {e}", file=sys.stderr)
        return 2
    itens.sort(key=lambda i: (NIVEIS.index(i["nivel"]), i["data_limite"] or referencia, i["sku"]))
    saida = Path(args.saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(gerar_relatorio(referencia, itens, fornecedores,
                                     cotacoes_presente), encoding="utf-8")
    com_conc = sum(1 for i in itens if len(i["opcoes"]) > 1)
    print(f"Relatório gerado: {saida}")
    print(f"Itens cotados: {len(itens)} | com concorrente: {com_conc} | "
          f"só fornecedor usual: {len(itens) - com_conc} | "
          f"cotacoes.csv: {'lido' if cotacoes_presente else 'ausente'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
