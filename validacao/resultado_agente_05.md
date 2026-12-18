# Resultado da validação — Agente 05 (Atendimento ao Cliente) · Varejo

Data: 18/12/2026 · Base: Loja Aurora (dados sintéticos, seed 42) · Validador: `validacao/validar_agente_05.py` (independente)

## Resultado contra o gabarito

- **Consultas processadas: 10/10** (simuladas em `dados/consultas.csv`)
- **Desfechos: 10/10 iguais ao gabarito** — 7 RESPONDIDAS pelo agente, 3 ENCAMINHADAS para humano (C07 negociação de desconto, C08 reclamação de defeito, C10 assunto fora do cadastro)
- Fidelidade ao dado conferida pelo validador:
  - Respostas de estoque citam a quantidade real da base (ex.: C09 — CAS-005 com 6 un)
  - Respostas de preço citam o preço de venda cadastrado em produtos.csv
  - Item em ruptura (C02 — CAM-003) respondido como "em falta", citando a previsão do pedido em trânsito (21/12/2026)
  - Item em falta sem trânsito (C06 — ACE-003) respondido sem inventar previsão
- Nenhuma resposta promete desconto, prazo ou disponibilidade que a base não confirma

## Critérios universais

- Falha limpa: sem `consultas.csv`, o agente parou (exit 2) e não gerou relatório ✔
- Fronteira: negociação, reclamação e assunto fora do cadastro são sempre de humano ✔

## Veredito

**Agente 05 aprovado, sem divergências.**
