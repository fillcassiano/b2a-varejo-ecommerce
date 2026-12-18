# Relatório de Previsão e Reposição — Sugestões de Compra

**Loja Aurora (empresa-modelo fictícia — dados sintéticos)**  
Data de referência: 17/12/2026 · Alertas do Agente 01 considerados: 12 · Agente 02 — Previsão e Reposição

> 10 sugestões de compra a partir dos alertas do Agente 01; 9 com data limite já vencida (pedir já): ACE-003, CAL-001, CAM-007, CLT-001, VES-001, CAS-005, VES-007, CAL-006, CLT-003.

## Sugestões de compra (para aprovação humana)

| SKU | Descrição | Urgência (Ag. 01) | Estoque | Mínimo | Média/dia | Em trânsito | Qtd sugerida | Fornecedor usual | Prazo | Data limite |
|---|---|---|---|---|---|---|---|---|---|---|
| ACE-003 | Bolsa transversal | CRÍTICA | 0 | 33 | 1.70 | 0 | **84 un** | Acessórios Prisma (F05) | 6 dias | 17/12/2026 — PEDIR JÁ |
| CAL-001 | Calça jeans skinny | CRÍTICA | 0 | 33 | 2.27 | 0 | **101 un** | Denim Prime Confecções (F03) | 12 dias | 17/12/2026 — PEDIR JÁ |
| CAM-007 | Camiseta polo piquet | CRÍTICA | 0 | 41 | 1.80 | 0 | **95 un** | Basics Brasil Têxtil (F07) | 5 dias | 17/12/2026 — PEDIR JÁ |
| CLT-001 | Tênis casual couro | CRÍTICA | 0 | 32 | 2.00 | 0 | **92 un** | Calçados Serra Azul (F04) | 9 dias | 17/12/2026 — PEDIR JÁ |
| VES-001 | Vestido midi floral | CRÍTICA | 0 | 32 | 1.97 | 0 | **91 un** | Festa & Gala Confecções (F06) | 14 dias | 17/12/2026 — PEDIR JÁ |
| CAS-005 | Moletom com capuz | ALTA | 6 | 26 | 2.03 | 0 | **81 un** | Inverno Sul Malhas (F08) | 11 dias | 17/12/2026 — PEDIR JÁ |
| VES-007 | Conjunto saia e cropped | ALTA | 5 | 25 | 2.30 | 0 | **89 un** | Festa & Gala Confecções (F06) | 14 dias | 17/12/2026 — PEDIR JÁ |
| CAL-006 | Calça legging | MÉDIA | 9 | 29 | 1.50 | 10 | **55 un** | Denim Prime Confecções (F03) | 12 dias | 17/12/2026 — PEDIR JÁ |
| CLT-003 | Sandália rasteira | MÉDIA | 3 | 23 | 0.57 | 0 | **37 un** | Calçados Serra Azul (F04) | 9 dias | 17/12/2026 — PEDIR JÁ |
| ACE-008 | Meia cano alto (par) | BAIXA | 40 | 60 | 2.03 | 0 | **81 un** | Acessórios Prisma (F05) | 6 dias | 30/12/2026 |

## Atenção — fornecedor com atraso médio alto

O atraso médio é fato da base, mostrado para o humano decidir; não entra no cálculo da data limite.

| Fornecedor | Atraso médio | Itens |
|---|---|---|
| Denim Prime Confecções (F03) | 3.6 dias | CAL-001, CAL-006 |
| Festa & Gala Confecções (F06) | 4.1 dias | VES-001, VES-007 |

## Sem sugestão de compra

Alertas do Agente 01 em que estoque + trânsito já cobrem o alvo (mínimo + 30 dias de demanda): nada a comprar nesta rodada.

| SKU | Descrição | Urgência (Ag. 01) | Motivo |
|---|---|---|---|
| CAM-001 | Camiseta básica algodão | BAIXA | estoque + trânsito cobrem o alvo |
| CAM-003 | Camiseta estampada urbana | ALTA | estoque + trânsito cobrem o alvo |

---
Relatório gerado pelo Agente 02. Quantidade sugerida = demanda prevista (média diária de 30 dias × 30) + estoque mínimo − estoque atual − trânsito, arredondada para cima. O agente sugere; quem aprova e compra é humano.
