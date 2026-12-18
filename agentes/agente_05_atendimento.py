#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente 05 — Atendimento ao Cliente (Projeto Varejo e E-commerce, B2A).

Missão (desenho do segmento, agente nº 8 do mapa): responder o cliente em
segundos nas dúvidas administrativas e comerciais simples — produto,
preço, estoque e prazo — consultando a base da loja; registrar tudo e
passar para humano o que é negociação sensível ou reclamação.

Entradas (CSV, pasta dados/ por padrão):
  - consultas.csv  consulta_id, canal, tipo, sku, mensagem
                   tipos: estoque, preco, prazo, negociacao, reclamacao, outro
  - estoque.csv    posição atual (fonte da resposta de estoque)
  - produtos.csv   preço de venda e fornecedor usual (fonte de preço)
  - fornecedores.csv  prazo do fornecedor usual (previsão quando falta)
  - transito.csv   pedido a caminho (previsão de chegada quando falta)
  - vendas.csv     só para a data de referência (maior data)

REGRAS:
  1) tipo=estoque: responde SOMENTE com o estoque da base — "temos N un"
     ou "está em falta"; em falta com pedido em trânsito, informa a data
     prevista do trânsito; sem trânsito, diz que não há previsão
     cadastrada. Nunca promete o que a base não confirma.
  2) tipo=preco: responde o preço de venda cadastrado em produtos.csv.
  3) tipo=prazo: com estoque, vale a regra cadastrada da loja (postagem
     em 1 dia útil); sem estoque, informa a falta e a previsão do
     trânsito, se houver.
  4) tipo=negociacao, reclamacao ou outro: NÃO responde conteúdo —
     ENCAMINHA para humano, com o motivo. Desconto fora da tabela,
     reclamação e qualquer assunto fora do cadastro são decisão humana.
  5) Consulta de estoque/preço/prazo com SKU fora da base é erro de
     entrada (falha limpa): a base de consultas é simulada e conferida.

O agente NÃO faz: não negocia, não promete desconto, não trata
reclamação, não inventa prazo nem disponibilidade.

Exceções (falha limpa): arquivo faltando, coluna ausente/renomeada,
valor inválido, tipo de consulta desconhecido, SKU desconhecido ->
PARA, nomeia arquivo/campo, sem relatório parcial, código 2.

Saída: agentes/saidas/relatorio_atendimento.md
Uso: python3 agentes/agente_05_atendimento.py [--dados PASTA] [--saida ARQUIVO]
Somente biblioteca padrão do Python 3.
"""

import argparse
import csv
import sys
from datetime import date
from pathlib import Path

COLUNAS_CONSULTAS = ["consulta_id", "canal", "tipo", "sku", "mensagem"]
COLUNAS_ESTOQUE = ["sku", "descricao", "categoria", "estoque_atual",
                   "estoque_minimo", "giro", "unidade"]
COLUNAS_PRODUTOS = ["sku", "descricao", "categoria", "variacao", "custo",
                    "preco_venda", "estoque_minimo", "fornecedor_id"]
COLUNAS_FORNECEDORES = ["fornecedor_id", "nome", "prazo_prometido_dias",
                        "condicao_pagamento", "pedido_minimo_reais",
                        "atraso_medio_dias", "entregas_atrasadas_pct"]
COLUNAS_TRANSITO = ["pedido_ref", "sku", "fornecedor_id", "quantidade",
                    "data_prevista"]
COLUNAS_VENDAS = ["data", "sku", "canal", "quantidade", "preco_unitario"]
TIPOS_RESPONDE = ("estoque", "preco", "prazo")
TIPOS_ENCAMINHA = ("negociacao", "reclamacao", "outro")
REGRA_POSTAGEM = "postagem em 1 dia útil (regra cadastrada da loja)"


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


def fmt_moeda(v):
    return "R$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_data(d):
    return d.strftime("%d/%m/%Y")


def responder(consulta, estoque, produtos, transito):
    """Monta a resposta (ou o encaminhamento) de uma consulta."""
    tipo, sku = consulta["tipo"], consulta["sku"]
    if tipo in TIPOS_ENCAMINHA:
        motivo = {"negociacao": "negociação/desconto é decisão humana",
                  "reclamacao": "reclamação é tratada por humano",
                  "outro": "assunto fora do cadastro de respostas do agente"}[tipo]
        return "ENCAMINHADA", f"Encaminhada para atendente humano — {motivo}."
    item_e = estoque[sku]
    item_p = produtos[sku]
    nome = f"{item_p['descricao']} {item_p['variacao']}"
    qtd = item_e["estoque"]
    chegada = transito.get(sku)
    if tipo == "estoque":
        if qtd > 0:
            return "RESPONDIDA", (f"Sim, temos {qtd} un de {nome} em estoque. "
                                  f"Posso reservar para você?")
        if chegada:
            return "RESPONDIDA", (f"No momento o item {nome} está em falta. "
                                  f"Temos reposição prevista para "
                                  f"{fmt_data(chegada)}. Quer que eu avise "
                                  f"quando chegar?")
        return "RESPONDIDA", (f"No momento o item {nome} está em falta e "
                              f"ainda não há previsão de reposição cadastrada. "
                              f"Quer que eu avise quando chegar?")
    if tipo == "preco":
        return "RESPONDIDA", (f"O {nome} custa {fmt_moeda(item_p['preco_venda'])}. "
                              f"Posso ajudar em mais alguma coisa?")
    # tipo == prazo
    if qtd > 0:
        return "RESPONDIDA", (f"Temos o {nome} em estoque: comprando hoje, a "
                              f"{REGRA_POSTAGEM}.")
    if chegada:
        return "RESPONDIDA", (f"O {nome} está em falta no momento; a "
                              f"reposição está prevista para "
                              f"{fmt_data(chegada)}, e o envio acontece na "
                              f"chegada, conforme a {REGRA_POSTAGEM}.")
    return "RESPONDIDA", (f"O {nome} está em falta no momento e ainda não "
                          f"há previsão de reposição cadastrada.")


def gerar_relatorio(referencia, resultados):
    respondidas = [r for r in resultados if r["desfecho"] == "RESPONDIDA"]
    encaminhadas = [r for r in resultados if r["desfecho"] == "ENCAMINHADA"]
    linhas = [
        "# Relatório de Atendimento ao Cliente",
        "",
        "**Loja Aurora (empresa-modelo fictícia — dados sintéticos)**  ",
        f"Data de referência: {fmt_data(referencia)} · Consultas simuladas: "
        f"{len(resultados)} · Respondidas pelo agente: {len(respondidas)} · "
        f"Encaminhadas para humano: {len(encaminhadas)} · Agente 05 — "
        f"Atendimento ao Cliente",
        "",
        f"> {len(respondidas)} consultas respondidas a partir da base "
        f"(estoque, preço e prazo cadastrados); {len(encaminhadas)} "
        f"encaminhadas para humano (negociação, reclamação ou assunto fora "
        f"do cadastro). Nenhuma resposta promete o que a base não confirma.",
        "",
        "## Consultas do dia (simuladas)",
        "",
        "| Consulta | Canal | Tipo | SKU | Desfecho | Resposta / Encaminhamento |",
        "|---|---|---|---|---|---|",
    ]
    for r in resultados:
        linhas.append(f"| {r['consulta_id']} | {r['canal']} | {r['tipo']} | "
                      f"{r['sku'] or '—'} | {r['desfecho']} | {r['resposta']} |")
    linhas += ["", "---",
               "Relatório gerado pelo Agente 05 a partir de consultas.csv "
               "(simuladas), estoque.csv, produtos.csv e transito.csv. "
               "Respostas usam apenas fatos da base; negociação, reclamação "
               "e assuntos fora do cadastro são sempre de humano."]
    return "\n".join(linhas) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Agente 05 — Atendimento ao Cliente (Varejo)")
    base = Path(__file__).resolve().parent.parent
    parser.add_argument("--dados", default=str(base / "dados"))
    parser.add_argument("--saida", default=str(base / "agentes" / "saidas" / "relatorio_atendimento.md"))
    args = parser.parse_args()
    dados = Path(args.dados)
    try:
        consultas_raw = ler_csv(dados / "consultas.csv", COLUNAS_CONSULTAS, "consultas")
        estoque = {}
        for l in ler_csv(dados / "estoque.csv", COLUNAS_ESTOQUE, "estoque"):
            sku = (l["sku"] or "").strip()
            if not sku:
                raise FalhaDeEntrada("arquivo estoque.csv: linha sem SKU")
            atual = inteiro(l["estoque_atual"], "estoque.csv", "estoque_atual", sku)
            if atual < 0:
                raise FalhaDeEntrada(f"arquivo estoque.csv: estoque negativo no SKU {sku}")
            estoque[sku] = {"estoque": atual}
        produtos = {}
        for l in ler_csv(dados / "produtos.csv", COLUNAS_PRODUTOS, "produtos"):
            sku = (l["sku"] or "").strip()
            if not sku:
                raise FalhaDeEntrada("arquivo produtos.csv: linha sem SKU")
            produtos[sku] = {
                "descricao": l["descricao"], "variacao": l["variacao"],
                "preco_venda": dinheiro(l["preco_venda"], "produtos.csv",
                                        "preco_venda", sku)}
        # fornecedores.csv é lido para validar a base (o agente confere a
        # existência do cadastro; a previsão usa o trânsito, não o prazo).
        ler_csv(dados / "fornecedores.csv", COLUNAS_FORNECEDORES, "fornecedores")
        transito = {}
        for l in ler_csv(dados / "transito.csv", COLUNAS_TRANSITO, "trânsito"):
            sku = (l["sku"] or "").strip()
            try:
                prevista = date.fromisoformat((l["data_prevista"] or "").strip())
            except ValueError:
                raise FalhaDeEntrada(
                    f"arquivo transito.csv: data_prevista inválida para o SKU {sku}")
            if sku not in transito or prevista < transito[sku]:
                transito[sku] = prevista
        vendas = ler_csv(dados / "vendas.csv", COLUNAS_VENDAS, "vendas")
        if not vendas:
            raise FalhaDeEntrada("arquivo vendas.csv: nenhuma linha de venda")
        try:
            referencia = max(date.fromisoformat((l["data"] or "").strip())
                             for l in vendas)
        except ValueError:
            raise FalhaDeEntrada("arquivo vendas.csv: campo 'data' com valor inválido")
    except FalhaDeEntrada as e:
        print(f"AGENTE 05 PAROU — {e}", file=sys.stderr)
        return 2

    resultados = []
    for l in consultas_raw:
        cid = (l["consulta_id"] or "").strip()
        tipo = (l["tipo"] or "").strip().lower()
        sku = (l["sku"] or "").strip()
        if not cid:
            print("AGENTE 05 PAROU — arquivo consultas.csv: linha sem consulta_id",
                  file=sys.stderr)
            return 2
        if tipo not in TIPOS_RESPONDE + TIPOS_ENCAMINHA:
            print(f"AGENTE 05 PAROU — arquivo consultas.csv: tipo desconhecido "
                  f"na consulta {cid}: {l['tipo']!r}", file=sys.stderr)
            return 2
        if tipo in TIPOS_RESPONDE and sku not in estoque:
            print(f"AGENTE 05 PAROU — arquivo consultas.csv: SKU desconhecido "
                  f"na consulta {cid}: {sku}", file=sys.stderr)
            return 2
        consulta = {"consulta_id": cid, "canal": (l["canal"] or "").strip(),
                    "tipo": tipo, "sku": sku}
        desfecho, resposta = responder(consulta, estoque, produtos, transito)
        resultados.append({**consulta, "desfecho": desfecho, "resposta": resposta})
    resultados.sort(key=lambda r: r["consulta_id"])
    saida = Path(args.saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(gerar_relatorio(referencia, resultados), encoding="utf-8")
    print(f"Relatório gerado: {saida}")
    print(f"Consultas: {len(resultados)} | respondidas: "
          f"{sum(1 for r in resultados if r['desfecho'] == 'RESPONDIDA')} | "
          f"encaminhadas: {sum(1 for r in resultados if r['desfecho'] == 'ENCAMINHADA')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
