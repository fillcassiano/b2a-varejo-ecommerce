#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Validador do Agente 06 — Gerente Orquestrador (Varejo). NÃO importa o
código do agente.

Confere, de forma independente:
 1) cada número do resumo do dia é igual ao número correspondente no
    relatório-fonte (ruptura, reposição, cotação, pedidos, atendimento)
    — o orquestrador não pode acrescentar fato novo;
 2) as contagens de urgência somam o total de alertas do resumo;
 3) falha limpa: com a pasta de saídas vazia, o agente sai com código 2
    nomeando o relatório que falta.

Uso: python3 validacao/validar_agente_06.py
Sai com 0 se tudo confere; 1 listando as divergências.
Somente biblioteca padrão do Python 3.
"""

import re
import subprocess
import sys
import tempfile
from pathlib import Path

ERROS = []


def ok(cond, msg):
    print(("✔ " if cond else "✘ ") + msg)
    if not cond:
        ERROS.append(msg)
    return cond


def num(texto, padrao):
    m = re.search(padrao, texto)
    return m.group(1) if m else None


def main():
    base = Path(__file__).resolve().parent.parent
    saidas = base / "agentes" / "saidas"
    resumo = (saidas / "relatorio_do_dia.md").read_text(encoding="utf-8")
    rup = (saidas / "relatorio_ruptura.md").read_text(encoding="utf-8")
    rep = (saidas / "relatorio_reposicao.md").read_text(encoding="utf-8")
    cot = (saidas / "relatorio_cotacao.md").read_text(encoding="utf-8")
    ped = (saidas / "relatorio_pedidos.md").read_text(encoding="utf-8")
    ate = (saidas / "relatorio_atendimento.md").read_text(encoding="utf-8")

    pares = [
        ("itens monitorados", r"Itens monitorados: ([\d.]+)", rup,
         r"Itens monitorados: ([\d.]+)", resumo),
        ("sugestões de compra", r"(\d+) sugestões de compra", rep,
         r"Sugestões de compra do Agente 02: (\d+)", resumo),
        ("custo total da cotação", r"custo total recomendado (R\$ [\d.]+,\d{2})", cot,
         r"cotação \(Agente 03\): (R\$ [\d.]+,\d{2})", resumo),
        ("pedidos gerados", r"Pedidos gerados: (\d+)", ped,
         r"\(Agente 04\): (\d+) pedidos", resumo),
        ("itens aprovados", r"Itens aprovados: (\d+)", ped,
         r"(\d+) itens aprovados", resumo),
        ("itens recusados", r"Itens recusados: (\d+)", ped,
         r"(\d+) recusados", resumo),
        ("total geral dos pedidos", r"total geral (R\$ [\d.]+,\d{2})", ped,
         r"total geral (R\$ [\d.]+,\d{2})", resumo),
        ("consultas", r"Consultas simuladas: (\d+)", ate,
         r"Consultas simuladas do dia: (\d+)", resumo),
        ("respondidas", r"Respondidas pelo agente: (\d+)", ate,
         r"Respondidas pelo agente: (\d+)", resumo),
        ("encaminhadas", r"Encaminhadas para humano: (\d+)", ate,
         r"Encaminhadas para humano: (\d+)", resumo),
    ]
    for rotulo, pad_f, fonte, pad_r, _ in [(p[0], p[1], p[2], p[3], p[4]) for p in pares]:
        vf, vr = num(fonte, pad_f), num(resumo, pad_r)
        ok(vf is not None and vf == vr,
           f"{rotulo}: fonte {vf} == resumo {vr}")
    for nivel in ("CRÍTICA", "ALTA", "MÉDIA", "BAIXA"):
        vf = num(rup, rf"\| {nivel} \| (\d+) \|")
        vr = num(resumo, rf"{nivel} (\d+)")
        ok(vf == vr, f"urgência {nivel}: fonte {vf} == resumo {vr}")
    soma = sum(int(num(resumo, rf"{n} (\d+)")) for n in ("CRÍTICA", "ALTA", "MÉDIA", "BAIXA"))
    total = int(num(resumo, r"Dia consolidado: (\d+) alertas"))
    ok(soma == total, f"soma das urgências ({soma}) == total de alertas ({total})")
    ok("sem fato novo" in resumo, "fronteira declarada (consolida sem fato novo)")

    agente = base / "agentes" / "agente_06_orquestrador.py"
    with tempfile.TemporaryDirectory() as tmp:
        proc = subprocess.run([sys.executable, str(agente), "--saidas", tmp,
                               "--saida", str(Path(tmp) / "q.md")],
                              capture_output=True, text=True)
        ok(proc.returncode == 2 and "relatorio_ruptura.md" in proc.stderr,
           "falha limpa: pasta de saídas vazia -> exit 2 nomeando o relatório")

    if ERROS:
        print(f"\nDIVERGÊNCIAS: {len(ERROS)}")
        return 1
    print("\nVALIDAÇÃO OK: nenhuma divergência.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
