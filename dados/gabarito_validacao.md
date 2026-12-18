# Gabarito de validação — Loja Aurora (dados SINTÉTICOS)

> Gerado por `gerar_dados.py` (seed 42). Material do validador.
> **Os agentes nunca leem este arquivo** (nem o `gabarito.json`).
> Histórico: 2026-09-19 a 2026-12-17 (90 dias).

## 1. Rupturas plantadas — 6 SKUs com estoque zero e venda recente

- `CAM-003` — Camiseta estampada urbana Cinza P (giro alto, mínimo 29, estoque 0)
- `CAM-007` — Camiseta polo piquet Marinho P (giro alto, mínimo 41, estoque 0)
- `CAL-001` — Calça jeans skinny Azul 38 (giro alto, mínimo 33, estoque 0)
- `VES-001` — Vestido midi floral Floral M (giro alto, mínimo 32, estoque 0)
- `CLT-001` — Tênis casual couro Branco 39 (giro alto, mínimo 32, estoque 0)
- `ACE-003` — Bolsa transversal Caramelo U (giro alto, mínimo 33, estoque 0)

- Com trânsito que cobre o mínimo (regra 4, urgência rebaixada): `CAM-003`.

## 2. Abaixo do mínimo — 6 SKUs

- `CAM-001` — Camiseta básica algodão Preta M (giro alto, mínimo 42, estoque 22)
- `CAL-006` — Calça legging Preta M (giro alto, mínimo 29, estoque 9)
- `VES-007` — Conjunto saia e cropped Lilás M (giro alto, mínimo 25, estoque 5)
- `CLT-003` — Sandália rasteira Nude 37 (giro medio, mínimo 23, estoque 3)
- `ACE-008` — Meia cano alto (par) Branca U (giro alto, mínimo 60, estoque 40)
- `CAS-005` — Moletom com capuz Mescla G (giro alto, mínimo 26, estoque 6)

- Com trânsito que cobre o mínimo (rebaixa um nível): `CAM-001`.
- Com trânsito que NÃO cobre o mínimo (mantém o nível): `CAL-006`.

## 3. Parados há 60+ dias e abaixo do mínimo — "revisar mínimo"

- `CAM-009` — Camiseta tie-dye Multicor G (giro baixo, mínimo 18, estoque 8)
- `VES-006` — Vestido chemise Branco G (giro baixo, mínimo 14, estoque 4)

## 4. Sem estoque mínimo cadastrado em estoque.csv — lista à parte, sem alerta

- `CAL-008` — Bermuda de sarja Caqui 40 (giro medio, mínimo 17, estoque 54)
- `ACE-006` — Carteira couro Preta U (giro medio, mínimo 19, estoque 27)
- `CAS-003` — Jaqueta corta-vento Preta P (giro medio, mínimo 15, estoque 47)

## 5. Fornecedores cronicamente atrasados (atraso médio ≥ 3 dias)

- `F03` — Denim Prime Confecções (atraso médio 3,6 dias; 45% das entregas atrasadas)
- `F06` — Festa & Gala Confecções (atraso médio 4,1 dias; 52% das entregas atrasadas)

## 6. Preço de venda abaixo do custo — 2 SKUs (backlog: Agente de Precificação)

- `ACE-004` — Óculos de sol Tartaruga U (giro baixo, mínimo 17, estoque 65)
- `CLT-007` — Sandália salto bloco Dourada 36 (giro baixo, mínimo 11, estoque 27)

## 7. Consultas do Agente 05 — desfecho esperado

- `C01` (estoque): RESPONDIDA
- `C02` (estoque): RESPONDIDA
- `C03` (preco): RESPONDIDA
- `C04` (preco): RESPONDIDA
- `C05` (prazo): RESPONDIDA
- `C06` (prazo): RESPONDIDA
- `C07` (negociacao): ENCAMINHADA
- `C08` (reclamacao): ENCAMINHADA
- `C09` (estoque): RESPONDIDA
- `C10` (outro): ENCAMINHADA
