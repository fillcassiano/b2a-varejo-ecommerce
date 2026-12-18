#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente 06 — Gerente Orquestrador (Projeto Varejo e E-commerce, B2A).

Missão (desenho do segmento, agente nº 1 do mapa): coordenar a equipe de
agentes e ser o "relatório vivo" do dono — consolida o resumo do dia
(vendas indiretas via estoque, rupturas, compras, atendimento e
pendências) a partir dos relatórios dos Agentes 01–05.

Entradas: os cinco relatórios em agentes/saidas/:
  - relatorio_ruptura.md     (Agente 01)
  - relatorio_reposicao.md   (Agente 02)
  - relatorio_cotacao.md     (Agente 03)
  - relatorio_pedidos.md     (Agente 04)
  - relatorio_atendimento.md (Agente 05)

REGRAS:
  1) O orquestrador NÃO acrescenta fato novo: todo número do resumo é
     extraído de um relatório da cadeia, com a fonte citada.
  2) Relatório faltando ou em formato inesperado -> PARA e nomeia qual
     (a cadeia do dia está incompleta; resumo parcial fingindo-se
     completo é pior que nenhum resumo).
  3) Datas de referência divergentes entre os relatórios -> PARA
     (relatórios de dias diferentes não se consolidam).

O agente NÃO faz: não decide, não aprova compra, não fala com cliente nem
fornecedor. Quem decide é o dono.

Saída: agentes/saidas/relatorio_do_dia.md
Uso: python3 agentes/agente_06_orquestrador.py [--saidas PASTA] [--saida ARQUIVO]
Somente biblioteca padrão do Python 3.
"""

import argparse
import re
import sys
from pathlib import Path

RELATORIOS = [
    ("ruptura", "relatorio_ruptura.md", "Agente 01 — Ruptura"),
    ("reposicao", "relatorio_reposicao.md", "Agente 02 — Previsão e Reposição"),
    ("cotacao", "relatorio_cotacao.md", "Agente 03 — Cotação"),
    ("pedidos", "relatorio_pedidos.md", "Agente 04 — Pedidos de Compra"),
    ("atendimento", "relatorio_atendimento.md", "Agente 05 — Atendimento"),
]


class FalhaDeEntrada(Exception):
    """Erro de entrada: o agente para e reporta, sem relatório parcial."""


def ler_relatorio(pasta: Path, arquivo: str, rotulo: str) -> str:
    caminho = pasta / arquivo
    if not caminho.exists():
        raise FalhaDeEntrada(
            f"relatório não encontrado: {arquivo} ({rotulo}). A cadeia do "
            f"dia está incompleta — rode o agente correspondente antes.")
    return caminho.read_text(encoding="utf-8")


def extrair(texto, padrao, rotulo, arquivo):
    m = re.search(padrao, texto)
    if not m:
        raise FalhaDeEntrada(
            f"relatório {arquivo}: não encontrei {rotulo} no formato esperado")
    return m


def data_referencia(texto, arquivo):
    m = extrair(texto, r"Data de referência: (\d{2}/\d{2}/\d{4})",
                "a data de referência", arquivo)
    return m.group(1)


def inteiro_br(texto_num):
    return int(texto_num.replace(".", ""))


def gerar_resumo(referencia, r):
    linhas = [
        "# Resumo do Dia — Gerente Orquestrador",
        "",
        "**Loja Aurora (empresa-modelo fictícia — dados sintéticos)**  ",
        f"Data de referência: {referencia} · Agente 06 — Gerente Orquestrador",
        "",
        f"> Dia consolidado: {r['alertas']} alertas de estoque "
        f"({r['rupturas']} em ruptura), {r['sugestoes']} sugestões de "
        f"compra, cotação recomendada de {r['cotacao_total']}, "
        f"{r['pedidos']} pedidos (rascunhos) aguardando envio humano e "
        f"{r['encaminhadas']} atendimentos nas mãos da equipe.",
        "",
        "## Estoque (Agente 01 — Ruptura)",
        "",
        f"- Itens monitorados: {r['monitorados']}",
        f"- Alertas por urgência: CRÍTICA {r['critica']} · ALTA {r['alta']} "
        f"· MÉDIA {r['media']} · BAIXA {r['baixa']}",
        f"- Itens em ruptura (estoque zero): {r['rupturas']}",
        f"- Parados para revisar mínimo: {r['revisar']} · Sem mínimo "
        f"definido: {r['sem_minimo']}",
        "",
        "## Compras (Agentes 02, 03 e 04)",
        "",
        f"- Sugestões de compra do Agente 02: {r['sugestoes']}",
        f"- Custo total recomendado na cotação (Agente 03): {r['cotacao_total']}",
        f"- Pedidos gerados a partir da aprovação humana (Agente 04): "
        f"{r['pedidos']} pedidos, {r['aprovados']} itens aprovados, "
        f"{r['recusados']} recusados, total geral {r['pedidos_total']}",
        "",
        "## Atendimento (Agente 05)",
        "",
        f"- Consultas simuladas do dia: {r['consultas']}",
        f"- Respondidas pelo agente: {r['respondidas']} · Encaminhadas "
        f"para humano: {r['encaminhadas']}",
        "",
        "## Pendências para o dono",
        "",
        f"- Enviar (ou não) os {r['pedidos']} pedidos de compra — são "
        f"rascunhos do Agente 04; o envio é ação humana.",
        f"- Tratar os {r['encaminhadas']} atendimentos encaminhados "
        f"(negociação, reclamação ou assunto fora do cadastro).",
        f"- Revisar o mínimo dos {r['revisar']} itens parados e cadastrar "
        f"o mínimo dos {r['sem_minimo']} itens sem monitoramento.",
        "",
        "---",
        "Resumo montado pelo Agente 06 SOMENTE a partir dos relatórios "
        "dos Agentes 01–05, sem fato novo. Detalhes em "
        "relatorio_ruptura.md, relatorio_reposicao.md, "
        "relatorio_cotacao.md, relatorio_pedidos.md e "
        "relatorio_atendimento.md.",
    ]
    return "\n".join(linhas) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Agente 06 — Gerente Orquestrador (Varejo)")
    base = Path(__file__).resolve().parent.parent
    parser.add_argument("--saidas", default=str(base / "agentes" / "saidas"))
    parser.add_argument("--saida", default=str(base / "agentes" / "saidas" / "relatorio_do_dia.md"))
    args = parser.parse_args()
    pasta = Path(args.saidas)
    try:
        textos = {chave: ler_relatorio(pasta, arq, rot)
                  for chave, arq, rot in RELATORIOS}
        datas = {chave: data_referencia(textos[chave], arq)
                 for chave, arq, _ in RELATORIOS}
        referencia = datas["ruptura"]
        divergentes = {k: v for k, v in datas.items() if v != referencia}
        if divergentes:
            raise FalhaDeEntrada(
                f"datas de referência divergentes entre relatórios: "
                f"{divergentes} (esperado {referencia} em todos)")
        rup = textos["ruptura"]
        monitorados = inteiro_br(extrair(
            rup, r"Itens monitorados: ([\d.]+)", "itens monitorados",
            "relatorio_ruptura.md").group(1))

        def nivel(nome):
            return inteiro_br(extrair(
                rup, rf"\| {nome} \| (\d+) \|", f"contagem {nome}",
                "relatorio_ruptura.md").group(1))
        critica, alta, media, baixa = (nivel("CRÍTICA"), nivel("ALTA"),
                                       nivel("MÉDIA"), nivel("BAIXA"))
        revisar = inteiro_br(extrair(
            rup, r"\| Revisar mínimo \(parados\) \| (\d+) \|",
            "contagem de parados", "relatorio_ruptura.md").group(1))
        sem_minimo = inteiro_br(extrair(
            rup, r"\| Sem mínimo definido \| (\d+) \|",
            "contagem de sem mínimo", "relatorio_ruptura.md").group(1))
        m = re.search(r"Hoje (\d+) itens? em ruptura", rup)
        rupturas = int(m.group(1)) if m else 0
        rep = textos["reposicao"]
        sugestoes = int(extrair(
            rep, r"(\d+) sugestões de compra", "número de sugestões",
            "relatorio_reposicao.md").group(1))
        cot = textos["cotacao"]
        cotacao_total = extrair(
            cot, r"custo total recomendado (R\$ [\d.]+,\d{2})",
            "custo total da cotação", "relatorio_cotacao.md").group(1)
        ped = textos["pedidos"]
        pedidos = int(extrair(ped, r"Pedidos gerados: (\d+)",
                              "número de pedidos", "relatorio_pedidos.md").group(1))
        aprovados = int(extrair(ped, r"Itens aprovados: (\d+)",
                                "itens aprovados", "relatorio_pedidos.md").group(1))
        recusados = int(extrair(ped, r"Itens recusados: (\d+)",
                                "itens recusados", "relatorio_pedidos.md").group(1))
        pedidos_total = extrair(
            ped, r"total geral (R\$ [\d.]+,\d{2})", "total geral dos pedidos",
            "relatorio_pedidos.md").group(1)
        ate = textos["atendimento"]
        consultas = int(extrair(ate, r"Consultas simuladas: (\d+)",
                                "número de consultas", "relatorio_atendimento.md").group(1))
        respondidas = int(extrair(ate, r"Respondidas pelo agente: (\d+)",
                                  "consultas respondidas", "relatorio_atendimento.md").group(1))
        encaminhadas = int(extrair(ate, r"Encaminhadas para humano: (\d+)",
                                   "consultas encaminhadas", "relatorio_atendimento.md").group(1))
    except FalhaDeEntrada as e:
        print(f"AGENTE 06 PAROU — {e}", file=sys.stderr)
        return 2
    r = {"monitorados": monitorados, "critica": critica, "alta": alta,
         "media": media, "baixa": baixa,
         "alertas": critica + alta + media + baixa, "rupturas": rupturas,
         "revisar": revisar, "sem_minimo": sem_minimo,
         "sugestoes": sugestoes, "cotacao_total": cotacao_total,
         "pedidos": pedidos, "aprovados": aprovados, "recusados": recusados,
         "pedidos_total": pedidos_total, "consultas": consultas,
         "respondidas": respondidas, "encaminhadas": encaminhadas}
    saida = Path(args.saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(gerar_resumo(referencia, r), encoding="utf-8")
    print(f"Relatório gerado: {saida}")
    print(f"Resumo do dia: {r['alertas']} alertas | {r['sugestoes']} sugestões "
          f"| {r['pedidos']} pedidos | {r['consultas']} consultas")
    return 0


if __name__ == "__main__":
    sys.exit(main())
