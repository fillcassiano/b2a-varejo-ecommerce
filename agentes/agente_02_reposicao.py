#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente 02 — Previsão e Reposição (Projeto Varejo e E-commerce, B2A).

Missão (desenho do segmento, agente nº 5 do mapa): comprar na hora certa,
na quantidade certa — transforma os alertas do Agente 01 (ruptura e abaixo
do mínimo) em SUGESTÕES de compra: quantidade, fornecedor usual e data
limite para pedir. O agente sugere; quem compra é humano.

Entradas (CSV, pasta dados/ por padrão):
  - estoque.csv, vendas.csv, transito.csv (mesma base do Agente 01)
  - produtos.csv     sku, descricao, categoria, variacao, custo, preco_venda,
                     estoque_minimo, fornecedor_id (fornecedor USUAL do item)
  - fornecedores.csv fornecedor_id, nome, prazo_prometido_dias,
                     condicao_pagamento, pedido_minimo_reais,
                     atraso_medio_dias, entregas_atrasadas_pct

QUEM ENTRA (fronteira com o Agente 01): somente itens alertados pelo
Agente 01 (zerados ou abaixo do mínimo, regras 1–4, com o rebaixamento da
regra 4). NÃO entram: parados há 60+ dias ("revisar mínimo") e itens sem
mínimo cadastrado.

REGRAS DE CÁLCULO (escolhas operacionais, documentadas):
  1) Previsão de demanda: média diária dos últimos 30 dias de vendas
     (mesma janela do Agente 01).
  2) Horizonte de cobertura alvo: 30 dias — a sugestão mira deixar o item,
     na chegada do pedido, com o estoque mínimo MAIS 30 dias de demanda.
  3) Quantidade sugerida = teto(demanda prevista no horizonte + mínimo
     − estoque atual − trânsito). Se <= 0, o item vai para "sem sugestão".
  4) Data limite = data de esgotamento do estoque atual (referência +
     parte inteira da cobertura; zerado esgota na referência) MENOS o
     prazo prometido do fornecedor usual. Vencida -> PEDIR JÁ.
  5) Atraso médio do fornecedor é só alerta; não entra na data limite.

O agente NÃO faz: não escolhe fornecedor (usa o usual de produtos.csv),
não cota preço (Agente 03), não emite pedido (Agente 04).

Exceções (falha limpa): arquivo faltando, coluna ausente/renomeada, valor
inválido ou estoque negativo -> PARA, nomeia arquivo/campo, sem relatório
parcial, código 2.

Saída: agentes/saidas/relatorio_reposicao.md
Uso: python3 agentes/agente_02_reposicao.py [--dados PASTA] [--saida ARQUIVO]
Somente biblioteca padrão do Python 3.
"""

import argparse
import csv
import math
import sys
from datetime import date, timedelta
from pathlib import Path

NIVEIS = ["CRÍTICA", "ALTA", "MÉDIA", "BAIXA"]
COLUNAS_ESTOQUE = ["sku", "descricao", "categoria", "estoque_atual",
                   "estoque_minimo", "giro", "unidade"]
COLUNAS_VENDAS = ["data", "sku", "canal", "quantidade", "preco_unitario"]
COLUNAS_TRANSITO = ["pedido_ref", "sku", "fornecedor_id", "quantidade",
                    "data_prevista"]
COLUNAS_PRODUTOS = ["sku", "descricao", "categoria", "variacao", "custo",
                    "preco_venda", "estoque_minimo", "fornecedor_id"]
COLUNAS_FORNECEDORES = ["fornecedor_id", "nome", "prazo_prometido_dias",
                        "condicao_pagamento", "pedido_minimo_reais",
                        "atraso_medio_dias", "entregas_atrasadas_pct"]
JANELA_DIAS = 30
HORIZONTE_DIAS = 30
DIAS_PARADO = 60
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


def inteiro(valor, arquivo, campo, sku):
    try:
        return int(str(valor).strip())
    except (TypeError, ValueError):
        raise FalhaDeEntrada(
            f"arquivo {arquivo}: campo '{campo}' inválido para o SKU {sku}: "
            f"{valor!r} (esperado número inteiro)")


def numero(valor, arquivo, campo, chave):
    try:
        return float(str(valor).strip().replace(",", "."))
    except (TypeError, ValueError):
        raise FalhaDeEntrada(
            f"arquivo {arquivo}: campo '{campo}' inválido para {chave}: {valor!r}")


def carregar_estoque(linhas):
    itens = {}
    for l in linhas:
        sku = (l["sku"] or "").strip()
        if not sku:
            raise FalhaDeEntrada("arquivo estoque.csv: linha sem SKU")
        atual = inteiro(l["estoque_atual"], "estoque.csv", "estoque_atual", sku)
        if atual < 0:
            raise FalhaDeEntrada(
                f"arquivo estoque.csv: estoque negativo no SKU {sku} "
                f"(estoque_atual = {atual}). Nenhum número foi corrigido.")
        bruto = (l["estoque_minimo"] or "").strip()
        giro = (l["giro"] or "").strip().lower()
        if giro not in ("alto", "medio", "baixo"):
            raise FalhaDeEntrada(
                f"arquivo estoque.csv: campo 'giro' inválido para o SKU {sku}: {l['giro']!r}")
        itens[sku] = {"sku": sku, "descricao": l["descricao"],
                      "categoria": l["categoria"], "giro": giro,
                      "unidade": l["unidade"], "estoque": atual,
                      "minimo": None if bruto == "" else
                                inteiro(bruto, "estoque.csv", "estoque_minimo", sku)}
    return itens


def analisar_vendas(linhas, itens):
    if not linhas:
        raise FalhaDeEntrada("arquivo vendas.csv: nenhuma linha de venda")
    try:
        datas = [date.fromisoformat((l["data"] or "").strip()) for l in linhas]
    except ValueError:
        raise FalhaDeEntrada("arquivo vendas.csv: campo 'data' com valor inválido")
    referencia = max(datas)
    corte = referencia - timedelta(days=JANELA_DIAS - 1)
    vendas_30d = {sku: 0 for sku in itens}
    ultima_venda = {}
    for l, d in zip(linhas, datas):
        sku = (l["sku"] or "").strip()
        if sku not in itens:
            continue
        qtd = inteiro(l["quantidade"], "vendas.csv", "quantidade", sku)
        if d >= corte:
            vendas_30d[sku] += qtd
        if sku not in ultima_venda or d > ultima_venda[sku]:
            ultima_venda[sku] = d
    return referencia, vendas_30d, ultima_venda


def carregar_transito(linhas, itens):
    transito = {}
    for l in linhas:
        sku = (l["sku"] or "").strip()
        if sku not in itens:
            continue
        qtd = inteiro(l["quantidade"], "transito.csv", "quantidade", sku)
        transito[sku] = transito.get(sku, 0) + qtd
    return transito


def carregar_produtos(linhas):
    produtos = {}
    for l in linhas:
        sku = (l["sku"] or "").strip()
        if not sku:
            raise FalhaDeEntrada("arquivo produtos.csv: linha sem SKU")
        produtos[sku] = {"sku": sku, "fornecedor_id": (l["fornecedor_id"] or "").strip()}
    return produtos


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
            "atraso_medio": numero(l["atraso_medio_dias"], "fornecedores.csv",
                                   "atraso_medio_dias", fid),
        }
    return fornecedores


def classificar(item, media_diaria, dias_sem_venda, qtd_transito):
    """Mesmas regras 1–5 do Agente 01 (fronteira: quem entra na reposição)."""
    estoque, minimo = item["estoque"], item["minimo"]
    cobertura = (estoque / media_diaria) if media_diaria > 0 else None
    zerado = estoque == 0
    abaixo = minimo is not None and estoque < minimo
    if dias_sem_venda >= DIAS_PARADO and (zerado or abaixo):
        return "REVISAR", cobertura
    if not zerado and not abaixo:
        return None, cobertura
    if zerado:
        nivel = "CRÍTICA" if item["giro"] in ("alto", "medio") else "MÉDIA"
    elif cobertura is None:
        nivel = "BAIXA"
    elif cobertura < 3:
        nivel = "ALTA"
    elif cobertura <= 7:
        nivel = "MÉDIA"
    else:
        nivel = "BAIXA"
    if qtd_transito > 0 and (estoque + qtd_transito) >= minimo:
        nivel = NIVEIS[min(NIVEIS.index(nivel) + 1, len(NIVEIS) - 1)]
    return nivel, cobertura


def fmt_data(d):
    return d.strftime("%d/%m/%Y")


def gerar_relatorio(referencia, sugestoes, sem_sugestao):
    pedir_ja = [s for s in sugestoes if s["pedir_ja"]]
    if pedir_ja:
        frase = (f"{len(sugestoes)} sugestões de compra a partir dos alertas "
                 f"do Agente 01; {len(pedir_ja)} com data limite já vencida "
                 f"(pedir já): " + ", ".join(s["sku"] for s in pedir_ja) + ".")
    else:
        frase = f"{len(sugestoes)} sugestões de compra a partir dos alertas do Agente 01."
    linhas = [
        "# Relatório de Previsão e Reposição — Sugestões de Compra",
        "",
        "**Loja Aurora (empresa-modelo fictícia — dados sintéticos)**  ",
        f"Data de referência: {fmt_data(referencia)} · Alertas do Agente 01 "
        f"considerados: {len(sugestoes) + len(sem_sugestao)} · Agente 02 — "
        f"Previsão e Reposição",
        "",
        f"> {frase}",
        "",
        "## Sugestões de compra (para aprovação humana)",
        "",
        "| SKU | Descrição | Urgência (Ag. 01) | Estoque | Mínimo | Média/dia | Em trânsito | Qtd sugerida | Fornecedor usual | Prazo | Data limite |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for s in sugestoes:
        limite = fmt_data(s["data_limite"]) + (" — PEDIR JÁ" if s["pedir_ja"] else "")
        linhas.append(
            f"| {s['sku']} | {s['descricao']} | {s['nivel']} | {s['estoque']} "
            f"| {s['minimo']} | {s['media_diaria']:.2f} | {s['transito']} "
            f"| **{s['qtd']} {s['unidade']}** | {s['fornecedor_nome']} "
            f"({s['fornecedor_id']}) | {s['prazo']} dias | {limite} |")
    linhas.append("")
    atrasados = [s for s in sugestoes if s["atraso_medio"] >= LIMITE_ATRASO_ALERTA]
    if atrasados:
        linhas += ["## Atenção — fornecedor com atraso médio alto", "",
                   "O atraso médio é fato da base, mostrado para o humano "
                   "decidir; não entra no cálculo da data limite.", "",
                   "| Fornecedor | Atraso médio | Itens |", "|---|---|---|"]
        vistos = {}
        for s in atrasados:
            vistos.setdefault((s["fornecedor_id"], s["fornecedor_nome"],
                               s["atraso_medio"]), []).append(s["sku"])
        for (fid, nome, atraso), skus in sorted(vistos.items()):
            linhas.append(f"| {nome} ({fid}) | {atraso:.1f} dias | {', '.join(skus)} |")
        linhas.append("")
    if sem_sugestao:
        linhas += ["## Sem sugestão de compra", "",
                   "Alertas do Agente 01 em que estoque + trânsito já cobrem "
                   "o alvo (mínimo + 30 dias de demanda): nada a comprar "
                   "nesta rodada.", "",
                   "| SKU | Descrição | Urgência (Ag. 01) | Motivo |",
                   "|---|---|---|---|"]
        for s in sem_sugestao:
            linhas.append(f"| {s['sku']} | {s['descricao']} | {s['nivel']} | "
                          f"estoque + trânsito cobrem o alvo |")
        linhas.append("")
    linhas += ["---",
               "Relatório gerado pelo Agente 02. Quantidade sugerida = "
               "demanda prevista (média diária de 30 dias × 30) + estoque "
               "mínimo − estoque atual − trânsito, arredondada para cima. "
               "O agente sugere; quem aprova e compra é humano."]
    return "\n".join(linhas) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Agente 02 — Previsão e Reposição (Varejo)")
    base = Path(__file__).resolve().parent.parent
    parser.add_argument("--dados", default=str(base / "dados"))
    parser.add_argument("--saida", default=str(base / "agentes" / "saidas" / "relatorio_reposicao.md"))
    args = parser.parse_args()
    dados = Path(args.dados)
    try:
        itens = carregar_estoque(ler_csv(dados / "estoque.csv", COLUNAS_ESTOQUE, "estoque"))
        referencia, vendas_30d, ultima_venda = analisar_vendas(
            ler_csv(dados / "vendas.csv", COLUNAS_VENDAS, "vendas"), itens)
        transito = carregar_transito(ler_csv(dados / "transito.csv", COLUNAS_TRANSITO, "trânsito"), itens)
        produtos = carregar_produtos(ler_csv(dados / "produtos.csv", COLUNAS_PRODUTOS, "produtos"))
        fornecedores = carregar_fornecedores(
            ler_csv(dados / "fornecedores.csv", COLUNAS_FORNECEDORES, "fornecedores"))
    except FalhaDeEntrada as e:
        print(f"AGENTE 02 PAROU — {e}", file=sys.stderr)
        return 2

    sugestoes, sem_sugestao = [], []
    for sku in sorted(itens):
        item = itens[sku]
        if item["minimo"] is None:
            continue
        media_diaria = vendas_30d.get(sku, 0) / JANELA_DIAS
        ultima = ultima_venda.get(sku)
        dias_sem_venda = (referencia - ultima).days if ultima else 10 ** 6
        nivel, cobertura = classificar(item, media_diaria, dias_sem_venda,
                                       transito.get(sku, 0))
        if nivel is None or nivel == "REVISAR":
            continue
        if sku not in produtos:
            print(f"AGENTE 02 PAROU — SKU {sku} do estoque não está em produtos.csv",
                  file=sys.stderr)
            return 2
        fid = produtos[sku]["fornecedor_id"]
        if fid not in fornecedores:
            print(f"AGENTE 02 PAROU — fornecedor {fid} do SKU {sku} não está em fornecedores.csv",
                  file=sys.stderr)
            return 2
        forn = fornecedores[fid]
        demanda = media_diaria * HORIZONTE_DIAS
        qtd = math.ceil(demanda + item["minimo"] - item["estoque"] - transito.get(sku, 0))
        registro = {**item, "nivel": nivel, "media_diaria": media_diaria,
                    "transito": transito.get(sku, 0),
                    "fornecedor_id": fid, "fornecedor_nome": forn["nome"],
                    "prazo": forn["prazo"], "atraso_medio": forn["atraso_medio"]}
        if qtd <= 0:
            sem_sugestao.append(registro)
            continue
        if cobertura is None:
            esgota = referencia
        else:
            esgota = referencia + timedelta(days=int(cobertura))
        data_limite = esgota - timedelta(days=forn["prazo"])
        pedir_ja = data_limite <= referencia
        if pedir_ja:
            data_limite = referencia
        registro.update({"qtd": qtd, "data_limite": data_limite, "pedir_ja": pedir_ja})
        sugestoes.append(registro)

    def chave(s):
        return (NIVEIS.index(s["nivel"]), s["data_limite"], s["sku"])
    sugestoes.sort(key=chave)
    sem_sugestao.sort(key=lambda s: s["sku"])
    saida = Path(args.saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(gerar_relatorio(referencia, sugestoes, sem_sugestao),
                     encoding="utf-8")
    print(f"Relatório gerado: {saida}")
    print(f"Sugestões: {len(sugestoes)} | sem sugestão: {len(sem_sugestao)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
