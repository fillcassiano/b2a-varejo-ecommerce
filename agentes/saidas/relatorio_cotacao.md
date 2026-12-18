# Relatório de Cotação — Mapa por Custo Total

**Loja Aurora (empresa-modelo fictícia — dados sintéticos)**  
Data de referência: 17/12/2026 · Sugestões do Agente 02 consideradas: 10 · Agente 03 — Cotação
Cotações concorrentes: cotacoes.csv não encontrado — comparação limitada ao custo cadastrado do fornecedor usual

> 10 itens cotados a partir das sugestões do Agente 02; custo total recomendado R$ 50.874,40. 0 com mais de uma cotação, 10 só com o fornecedor usual (sem base de comparação); 0 com recomendação diferente do fornecedor usual.

## Mapa de cotação (para aprovação humana)

| SKU | Descrição | Urgência (Ag. 01) | Qtd | Fornecedor recomendado | Preço unit. | Custo total | Prazo | Chegada prevista | Fonte do preço | Cotações | Alertas |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ACE-003 | Bolsa transversal | CRÍTICA | 84 un | Acessórios Prisma (F05) | R$ 79,90 | **R$ 6.711,60** | 6 dias | 23/12/2026 | custo cadastrado | 1 | PEDIR JÁ (Ag. 02); sem concorrente |
| CAL-001 | Calça jeans skinny | CRÍTICA | 101 un | Denim Prime Confecções (F03) | R$ 54,90 | **R$ 5.544,90** | 12 dias | 29/12/2026 | custo cadastrado | 1 | PEDIR JÁ (Ag. 02); sem concorrente; fornecedor com atraso médio de 3.6 dias |
| CAM-007 | Camiseta polo piquet | CRÍTICA | 95 un | Basics Brasil Têxtil (F07) | R$ 34,90 | **R$ 3.315,50** | 5 dias | 22/12/2026 | custo cadastrado | 1 | PEDIR JÁ (Ag. 02); sem concorrente |
| CLT-001 | Tênis casual couro | CRÍTICA | 92 un | Calçados Serra Azul (F04) | R$ 129,90 | **R$ 11.950,80** | 9 dias | 26/12/2026 | custo cadastrado | 1 | PEDIR JÁ (Ag. 02); sem concorrente |
| VES-001 | Vestido midi floral | CRÍTICA | 91 un | Festa & Gala Confecções (F06) | R$ 69,90 | **R$ 6.360,90** | 14 dias | 31/12/2026 | custo cadastrado | 1 | PEDIR JÁ (Ag. 02); sem concorrente; fornecedor com atraso médio de 4.1 dias |
| CAS-005 | Moletom com capuz | ALTA | 81 un | Inverno Sul Malhas (F08) | R$ 69,90 | **R$ 5.661,90** | 11 dias | 28/12/2026 | custo cadastrado | 1 | PEDIR JÁ (Ag. 02); sem concorrente |
| VES-007 | Conjunto saia e cropped | ALTA | 89 un | Festa & Gala Confecções (F06) | R$ 74,90 | **R$ 6.666,10** | 14 dias | 31/12/2026 | custo cadastrado | 1 | PEDIR JÁ (Ag. 02); sem concorrente; fornecedor com atraso médio de 4.1 dias |
| CAL-006 | Calça legging | MÉDIA | 55 un | Denim Prime Confecções (F03) | R$ 29,90 | **R$ 1.644,50** | 12 dias | 29/12/2026 | custo cadastrado | 1 | PEDIR JÁ (Ag. 02); sem concorrente; fornecedor com atraso médio de 3.6 dias |
| CLT-003 | Sandália rasteira | MÉDIA | 37 un | Calçados Serra Azul (F04) | R$ 59,90 | **R$ 2.216,30** | 9 dias | 26/12/2026 | custo cadastrado | 1 | PEDIR JÁ (Ag. 02); sem concorrente |
| ACE-008 | Meia cano alto (par) | BAIXA | 81 un | Acessórios Prisma (F05) | R$ 9,90 | **R$ 801,90** | 6 dias | 23/12/2026 | custo cadastrado | 1 | sem concorrente |

## Resumo por fornecedor

| Fornecedor | Itens | Custo total recomendado | Pedido mínimo | Situação | Condição de pagamento |
|---|---|---|---|---|---|
| Denim Prime Confecções (F03) | CAL-001, CAL-006 | R$ 7.189,40 | R$ 1.500,00 | ok | 30/60 dias |
| Calçados Serra Azul (F04) | CLT-001, CLT-003 | R$ 14.167,10 | R$ 1.000,00 | ok | 30 dias |
| Acessórios Prisma (F05) | ACE-003, ACE-008 | R$ 7.513,50 | R$ 400,00 | ok | à vista |
| Festa & Gala Confecções (F06) | VES-001, VES-007 | R$ 13.027,00 | R$ 2.000,00 | ok | 30/60/90 dias |
| Basics Brasil Têxtil (F07) | CAM-007 | R$ 3.315,50 | R$ 600,00 | ok | à vista |
| Inverno Sul Malhas (F08) | CAS-005 | R$ 5.661,90 | R$ 900,00 | ok | 30 dias |

## Resumo por urgência

| Urgência | Itens | Custo total |
|---|---|---|
| CRÍTICA | 5 | R$ 33.883,70 |
| ALTA | 2 | R$ 12.328,00 |
| MÉDIA | 2 | R$ 3.860,80 |
| BAIXA | 1 | R$ 801,90 |

---
Como cada linha foi calculada: custo total = quantidade sugerida pelo Agente 02 × preço unitário (mercadoria; a base não tem frete, imposto nem desconto por volume). Preço do fornecedor usual = custo cadastrado em produtos.csv; preço de outro fornecedor só existe se estiver em cotacoes.csv — o agente não estima preço. Recomendação = menor custo total (empate: menor prazo, depois menor código). Chegada prevista = data de referência + prazo. Este relatório RECOMENDA para aprovação humana: não fecha compra e não emite pedido (Agente 04) e não contata fornecedor.
