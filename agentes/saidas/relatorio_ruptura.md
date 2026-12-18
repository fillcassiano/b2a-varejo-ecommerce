# Relatório de Ruptura — Loja Aurora

**Loja Aurora (empresa-modelo fictícia — dados sintéticos)**  
Data de referência: 17/12/2026 · Itens monitorados: 47 · Agente 01 — Ruptura

> Hoje 6 itens em ruptura, 5 em nível crítico exigindo ação imediata: ACE-003, CAL-001, CAM-007, CLT-001, VES-001.

## Resumo por urgência

| Urgência | Itens |
|---|---|
| CRÍTICA | 5 |
| ALTA | 3 |
| MÉDIA | 2 |
| BAIXA | 2 |
| Revisar mínimo (parados) | 2 |
| Sem mínimo definido | 3 |

## CRÍTICA

| SKU | Descrição | Estoque | Mínimo | Cobertura | Em trânsito |
|---|---|---|---|---|---|
| ACE-003 | Bolsa transversal | 0 | 33 | 0.0 dias | não |
| CAL-001 | Calça jeans skinny | 0 | 33 | 0.0 dias | não |
| CAM-007 | Camiseta polo piquet | 0 | 41 | 0.0 dias | não |
| CLT-001 | Tênis casual couro | 0 | 32 | 0.0 dias | não |
| VES-001 | Vestido midi floral | 0 | 32 | 0.0 dias | não |

## ALTA

| SKU | Descrição | Estoque | Mínimo | Cobertura | Em trânsito |
|---|---|---|---|---|---|
| CAM-003 | Camiseta estampada urbana | 0 | 29 | 0.0 dias | sim — cobre o mínimo |
| VES-007 | Conjunto saia e cropped | 5 | 25 | 2.2 dias | não |
| CAS-005 | Moletom com capuz | 6 | 26 | 3.0 dias | não |

## MÉDIA

| SKU | Descrição | Estoque | Mínimo | Cobertura | Em trânsito |
|---|---|---|---|---|---|
| CLT-003 | Sandália rasteira | 3 | 23 | 5.3 dias | não |
| CAL-006 | Calça legging | 9 | 29 | 6.0 dias | sim |

## BAIXA

| SKU | Descrição | Estoque | Mínimo | Cobertura | Em trânsito |
|---|---|---|---|---|---|
| CAM-001 | Camiseta básica algodão | 22 | 42 | 11.4 dias | sim — cobre o mínimo |
| ACE-008 | Meia cano alto (par) | 40 | 60 | 19.7 dias | não |

## Revisar mínimo — itens parados (sem urgência)

Sem venda há 60 dias ou mais: não é alerta de ruptura; o mínimo cadastrado precisa ser revisto.

| SKU | Descrição | Estoque | Mínimo | Última venda |
|---|---|---|---|---|
| CAM-009 | Camiseta tie-dye | 8 | 18 | 11/10/2026 |
| VES-006 | Vestido chemise | 4 | 14 | 30/09/2026 |

## Sem mínimo definido — sem alerta de ruptura

Itens sem estoque mínimo cadastrado: cadastrar o mínimo para entrarem no monitoramento.

| SKU | Descrição | Estoque | Giro |
|---|---|---|---|
| ACE-006 | Carteira couro | 27 | medio |
| CAL-008 | Bermuda de sarja | 54 | medio |
| CAS-003 | Jaqueta corta-vento | 47 | medio |

---
Relatório gerado pelo Agente 01 a partir de estoque.csv, vendas.csv e transito.csv. Cobertura = estoque ÷ média diária de vendas dos últimos 30 dias. O agente não sugere quantidade de compra (Agente 02) nem contata fornecedores.
