# CLAUDE.md — Projeto Varejo e E-commerce (B2A Agentes de IA)

Contexto para continuar o desenvolvimento neste repositório (Claude Code).

## Propósito

Construir e validar, sobre uma empresa-modelo fictícia, a cadeia principal
de agentes do pacote de **varejo e e-commerce** da B2A Agentes de IA
(empresa de Felipe Cassiano Vieira): agentes que empresas contratam para
trabalhar como funcionários digitais. O projeto prova lógica, fluxo e
clareza de saída com dado sintético — e vira demonstração comercial e
modelo de implantação em cliente.

Fontes de verdade (fora deste repositório, no workspace do Felipe):
- Mapa completo do segmento (19 agentes, 8 departamentos + orquestrador):
  `~/workspace/goals/b2a-service-sales-launch/files/projeto-empresa-agentes-varejo.md`
- Padrão de construção: o piloto `~/workspace/b2a/distribuidora-horizonte/`

## Convenções (não quebrar)

1. **Tudo sintético e rotulado.** A empresa-modelo é a "Loja Aurora",
   fictícia. Nenhum dado real entra aqui. Relatórios e README sempre
   deixam isso explícito.
2. **Sem ERP.** CSV é a fonte oficial de dados. Integração com ERP
   (ex.: Linx) é etapa de implantação no cliente, fora deste projeto.
3. **Somente biblioteca padrão do Python 3.** Nenhuma dependência externa.
4. **Código e documentação em português.**
5. **O agente nunca lê o gabarito** (`dados/gabarito_validacao.md` e
   `dados/gabarito.json`). Gabarito é material do validador.
6. **Falha limpa:** entrada quebrada (arquivo faltando, coluna renomeada,
   valor inválido, estoque negativo) → o agente para, nomeia
   arquivo/campo e não gera relatório parcial. Nunca "corrigir" número.
7. **Fronteira entre agentes:** cada agente faz só a sua função (Ruptura
   não sugere compra; Cotação não emite pedido; Atendimento não negocia).
   Agente recomenda e prepara; quem aprova o sensível é humano.
8. **Determinismo:** mesma entrada → mesma saída. Gerador com seed fixa
   (42). Ordenação de saída sempre explícita.
9. **Honestidade nos registros:** resultado de validação se escreve com o
   número real, passe ou falhe, em `validacao/`. Nunca maquiar.

## Estrutura

- `gerar_dados.py` — gera todo o dataset (seed 42) e o gabarito (.md + .json).
- `dados/` — CSVs + gabarito. Esquemas:
  - `produtos.csv`: sku, descricao, categoria, variacao, custo, preco_venda, estoque_minimo, fornecedor_id
  - `estoque.csv`: sku, descricao, categoria, estoque_atual, estoque_minimo, giro, unidade
    (estoque_minimo vazio = item sem mínimo cadastrado)
  - `vendas.csv`: data, sku, canal (loja|ecommerce), quantidade, preco_unitario
  - `transito.csv`: pedido_ref, sku, fornecedor_id, quantidade, data_prevista
  - `fornecedores.csv`: fornecedor_id, nome, prazo_prometido_dias, condicao_pagamento, pedido_minimo_reais, atraso_medio_dias, entregas_atrasadas_pct
  - `consultas.csv`: consulta_id, canal, tipo (estoque|preco|prazo|negociacao|reclamacao|outro), sku, mensagem
  - `aprovacao_cotacao.csv`: sku, decisao (APROVADO|RECUSADO), quantidade_aprovada (vazia = mantém a cotada), observacao
  - `cotacoes.csv` (opcional, não existe na base atual): sku, fornecedor_id, preco_unitario, prazo_dias — cotações recebidas; sem ele, o Agente 03 cota só com o fornecedor usual
- `agentes/agente_NN_nome.py` — um arquivo por agente; saídas em `agentes/saidas/`.
- `validacao/validar_agente_NN.py` — validador independente (não importa o agente).
- `validacao/resultado_agente_NN.md` — resultado real de cada validação.

## Cadeia principal (construída e validada em 18/12/2026)

0. Fundação de Dados ✔ · 1. **Ruptura ✔** (regras 1–5 iguais às do piloto
   Distribuidora: zerado, abaixo do mínimo por cobertura, trânsito que
   cobre rebaixa um nível, parado 60+ dias vai para "revisar mínimo") ·
2. **Previsão e Reposição ✔** (qtd = teto(média diária 30d × 30 + mínimo
   − estoque − trânsito); data limite = esgotamento − prazo do fornecedor
   usual; vencida = PEDIR JÁ; atraso médio é só alerta) ·
3. **Cotação ✔** (lê o relatório do 02; preço do usual = custo cadastrado;
   concorrente só via cotacoes.csv; recomendação = menor custo total,
   desempate prazo e código; consistência com o 02 é conferida — divergiu,
   para) · 4. **Pedidos de Compra ✔** (exige aprovacao_cotacao.csv; sem
   aprovação não há pedido; quantidade aprovada ≠ cotada é destacada;
   pedidos PC-<ano>-NNN por fornecedor crescente) · 5. **Atendimento ✔**
   (responde estoque/preço/prazo só com fatos da base; negociação,
   reclamação e assunto fora do cadastro → encaminha para humano) ·
6. **Gerente Orquestrador ✔** (consolida os 5 relatórios sem fato novo;
   relatório faltando ou data divergente → para).

Backlog pós-cadeia (do mapa de 19, nesta ordem sugerida): Fornecedores,
Recebimento e Inventário, Vendas e Orçamentos, Pós-venda, Recuperação de
Carrinho, Catálogo, Precificação (usar os 2 itens abaixo do custo
plantados no gabarito), Conteúdo, Campanhas e Avaliações, Contas a Pagar
e Receber, Conciliação e Cobrança, RH e Escalas, Relatórios (BI).

## Regras de validação (todo agente, antes de avançar)

- Cenário principal contra o gabarito: alvo quantitativo escrito —
  registrar o número real em `validacao/resultado_agente_NN.md`.
- Falha limpa testada por agente (arquivo ausente → exit 2, sem saída).
- Critérios universais: fidelidade ao dado, repetibilidade, falha limpa,
  fronteira respeitada, leitura em 2 minutos.
- Agente reprovado: corrige-se a **regra**, nunca o critério.

## Decisões já tomadas (não reabrir sem o Felipe)

- Data de referência = maior data em `vendas.csv` (determinístico).
- Cobertura = estoque ÷ média diária dos últimos 30 dias; limiares da
  regra 3: < 3 dias = ALTA; 3–7 = MÉDIA; > 7 = BAIXA.
- Agente 05, tipo=prazo com estoque: regra cadastrada da loja = "postagem
  em 1 dia útil" (constante no código, declarada na resposta).
- Cenário de validação do Agente 04 = **simulação rotulada**: aprova 9 dos
  10 itens, recusa o ACE-008 e reduz o CAM-007 de 95 para 60. Resultado:
  6 pedidos, total R$ 48.851,00. Não é aprovação de compra real.
- Desvio consciente em relação ao piloto Distribuidora: o gabarito também
  é gravado em `gabarito.json` (legível por máquina) para os validadores
  não dependerem de listas digitadas à mão; o conteúdo é o mesmo do .md.
- Publicação (GitHub/LinkedIn) só na fase de vitrine, após validação.
  Nada se publica a partir deste repositório sem ordem expressa do Felipe.
