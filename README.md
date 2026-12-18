# Projeto Varejo e E-commerce — Empresa de Agentes de IA (B2A)

**Conceito:** a B2A cria agentes de IA que as empresas **contratam** para
trabalhar dentro delas, como funcionários digitais. Este projeto constrói e
valida, primeiro dentro de casa, a operação de uma loja de varejo (física +
e-commerce) rodada pela cadeia principal de agentes do segmento — para só
depois vender o mesmo pacote, já provado, a clientes reais.

**Empresa-modelo: Loja Aurora — fictícia do início ao fim.** Todos os dados
deste repositório são **sintéticos**, gerados por script para teste
(catálogo, estoque, vendas, fornecedores e consultas inventados). Nenhum
nome, preço ou número vem de empresa real.

Desenho completo do segmento (19 agentes, 8 departamentos):
`~/workspace/goals/b2a-service-sales-launch/files/projeto-empresa-agentes-varejo.md`

## O que já existe — cadeia principal completa (6/6 validados)

| Peça | Estado |
|---|---|
| Fundação de Dados (dataset sintético + gabarito de casos plantados) | ✔ pronta e reprodutível |
| **Agente 01 — Ruptura** (nº 6 do mapa) | ✔ validado (6/6 rupturas do gabarito, 0 inventadas) |
| **Agente 02 — Previsão e Reposição** (nº 5) | ✔ validado (12/12 alertas considerados; 10 sugestões, quantidades 10/10 pela fórmula) |
| **Agente 03 — Cotação** (nº 2) | ✔ validado (10/10 itens cotados, total recomendado R$ 50.874,40, sem concorrentes na base atual) |
| **Agente 04 — Pedidos de Compra** (nº 3) | ✔ validado (cenário simulado de aprovação: 6 pedidos, 9 aprovados, 1 recusado, 1 com quantidade reduzida, total R$ 48.851,00) |
| **Agente 05 — Atendimento ao Cliente** (nº 8) | ✔ validado (10/10 consultas com o desfecho do gabarito: 7 respondidas, 3 encaminhadas a humano) |
| **Agente 06 — Gerente Orquestrador** (nº 1) | ✔ validado (resumo do dia confere número a número com os relatórios-fonte) |
| Outros 13 agentes do mapa completo | backlog (ver `CLAUDE.md`) |

Relatórios em `agentes/saidas/` (ruptura, reposição, cotação, pedidos,
atendimento e o resumo do dia do orquestrador). Resultados das validações
em `validacao/resultado_agente_NN.md`.

## Estrutura

```
varejo-ecommerce/
├── README.md                  este arquivo
├── CLAUDE.md                  contexto para continuar o desenvolvimento
├── gerar_dados.py             gera o dataset sintético (seed fixa 42)
├── dados/                     CSVs da Aurora + gabarito de validação
│   ├── produtos.csv           47 SKUs, 6 categorias
│   ├── fornecedores.csv       8 fornecedores
│   ├── estoque.csv            posição atual por SKU (entrada do Agente 01)
│   ├── vendas.csv             90 dias de vendas (loja + e-commerce)
│   ├── transito.csv           pedidos a caminho (entrada do Agente 01)
│   ├── consultas.csv          consultas simuladas de clientes (Agente 05)
│   ├── aprovacao_cotacao.csv  decisão humana sobre a cotação (Agente 04; cenário atual é simulação rotulada)
│   ├── gabarito_validacao.md  casos plantados — o agente NUNCA lê
│   └── gabarito.json          mesma lista, legível por máquina (só validadores)
├── agentes/
│   ├── agente_01_ruptura.py … agente_06_orquestrador.py
│   └── saidas/                relatórios gerados
└── validacao/                 validadores independentes + resultados
```

## Como rodar

Pré-requisito: Python 3 (nenhuma dependência externa).

```bash
python3 gerar_dados.py                  # (re)gera o dataset em dados/
python3 agentes/agente_01_ruptura.py
python3 agentes/agente_02_reposicao.py
python3 agentes/agente_03_cotacao.py
python3 agentes/agente_04_pedidos.py    # exige dados/aprovacao_cotacao.csv
python3 agentes/agente_05_atendimento.py
python3 agentes/agente_06_orquestrador.py
python3 validacao/validar_agente_01.py  # … e os demais validadores
```

## Como a validação funciona

O gerador planta casos de propósito — 6 rupturas, 6 itens abaixo do
mínimo, 2 parados, 3 sem mínimo cadastrado, trânsito que cobre/não cobre,
2 fornecedores cronicamente atrasados, 2 itens abaixo do custo (backlog de
Precificação) e 10 consultas com desfecho esperado — e registra tudo no
gabarito. Cada agente roda contra a base e um **validador independente**
(que não importa o código do agente) confere a saída item a item:
**alvo é número, não impressão**. Agente reprovado não avança:
corrige-se a regra, nunca o critério.

## Ordem de construção (cadeia principal)

Fundação de Dados → **01 Ruptura** ✔ → **02 Previsão e Reposição** ✔ →
**03 Cotação** ✔ → **04 Pedidos de Compra** ✔ → **05 Atendimento** ✔ →
**06 Gerente Orquestrador** ✔. Cada agente consome a saída do anterior;
a ordem segue as dependências, não a preferência.

## Limites honestos deste projeto

Dado sintético prova lógica, fluxo e clareza da saída. **Não** prova
integração com ERP de cliente (ex.: Linx), economia em operação real nem
comportamento com dado real incompleto — essas provas pertencem ao
diagnóstico e à implantação em cada cliente. Sem ERP aqui de propósito:
CSV é a "fonte oficial". A cotação, hoje, só compara o fornecedor usual:
comparação entre fornecedores exige `dados/cotacoes.csv` com cotações
reais recebidas (o Agente 03 já sabe lê-lo).

## Publicação

Este projeto vira portfólio (GitHub e LinkedIn) **somente depois de
validado**, na fase de vitrine do plano — primeiro valida, depois publica.

---

*Projeto de Felipe Cassiano Vieira — B2A Agentes de IA. Construído em
18/12/2026 a partir do mapa de 19 agentes do varejo (18/12/2026), no mesmo
padrão do piloto Distribuidora Horizonte.*
