# Resultado da validação — Agente 02 (Previsão e Reposição) · Varejo

Data: 18/12/2026 · Base: Loja Aurora (dados sintéticos, seed 42) · Validador: `validacao/validar_agente_02.py` (independente)

## Resultado contra o gabarito

- Alertas do Agente 01 considerados: **12/12** (6 rupturas + 6 abaixo do mínimo, conforme o gabarito)
- **Sugestões de compra geradas: 10** — quantidades recalculadas pelo validador pela fórmula (média diária 30d × 30 + mínimo − estoque − trânsito, teto): **10/10 iguais**
- **Sem sugestão: 2** — CAM-001 e CAM-003: o pedido em trânsito já cobre o alvo (mínimo + 30 dias de demanda); comprar de novo seria duplicar
- Urgência, fornecedor usual e prazo de cada sugestão conferidos contra produtos.csv/fornecedores.csv: 10/10
- Data limite de cada sugestão (esgotamento − prazo do fornecedor) recalculada: 10/10
- Parados ("revisar mínimo") e itens sem mínimo ficaram fora, como manda a fronteira com o Agente 01

## Critérios universais

- Falha limpa: sem `produtos.csv`, o agente parou (exit 2) e não gerou relatório ✔
- Fronteira: o agente sugere quantidade/fornecedor/data limite; não cota preço nem emite pedido ✔

## Veredito

**Agente 02 aprovado, sem divergências.**
