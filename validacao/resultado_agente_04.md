# Resultado da validação — Agente 04 (Pedidos de Compra) · Varejo

Data: 18/12/2026 · Base: Loja Aurora (dados sintéticos, seed 42) · Validador: `validacao/validar_agente_04.py` (independente)

## Cenário de validação (simulação rotulada)

O arquivo `dados/aprovacao_cotacao.csv` é uma **simulação de decisão humana**, criada só para validar o agente (não é aprovação de compra real): 9 itens aprovados, 1 recusado (ACE-008, "adiado pelo humano nesta rodada") e 1 aprovado com quantidade reduzida (CAM-007: 95 → 60).

## Resultado

- **Pedidos gerados: 6** (PC-2026-001 a 006), agrupados por fornecedor em ordem crescente de código: F03, F04, F05, F06, F07, F08
- **Total geral: R$ 48.851,00** = cotação (R$ 50.874,40) − ACE-008 recusado (R$ 801,90) − redução do CAM-007 (35 × R$ 34,90 = R$ 1.221,50) ✔
- Quantidade aprovada × preço = custo da linha, conferido item a item pelo validador: 9/9
- Preço, prazo e chegada de cada linha idênticos aos da cotação (a aprovação não muda esses campos): 9/9
- Destaque "≠ cotada" aparece exatamente no CAM-007 ✔
- Item recusado fora dos pedidos e listado na seção de recusados ✔
- Pedidos são **rascunhos**: nenhum foi enviado a fornecedor

## Critérios universais

- Falha limpa: sem o arquivo de aprovação, o agente parou (exit 2) e não gerou relatório — sem aprovação humana registrada, não há pedido ✔
- Fronteira: o agente só gera pedido a partir de aprovação registrada ✔

## Veredito

**Agente 04 aprovado, sem divergências.**
