#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gerador de dados sintéticos — Loja Aurora (Varejo e E-commerce, B2A).

Empresa-modelo FICTÍCIA: loja de moda física + e-commerce. Todos os dados
são inventados por este script (seed fixa 42, reprodutível) para testar os
agentes do pacote de varejo da B2A. Nenhum dado real.

Gera em dados/:
  - produtos.csv       catálogo (60 SKUs, 6 categorias)
  - fornecedores.csv   8 fornecedores
  - estoque.csv        posição atual por SKU
  - vendas.csv         90 dias de vendas (canais: loja e ecommerce)
  - transito.csv       pedidos de compra a caminho
  - consultas.csv      consultas simuladas de clientes (entrada do Agente 05)
  - gabarito_validacao.md  erros plantados (os agentes NUNCA leem)
  - gabarito.json      mesma lista, legível por máquina (só validadores leem)

Erros/casos plantados (detalhe no gabarito):
  - 6 rupturas (estoque 0 com venda recente)
  - 6 itens abaixo do mínimo
  - 2 itens parados há 60+ dias e abaixo do mínimo ("revisar mínimo")
  - 3 itens sem estoque mínimo cadastrado em estoque.csv
  - trânsito que cobre o mínimo em 2 itens (1 ruptura, 1 abaixo do mínimo)
  - 2 fornecedores cronicamente atrasados
  - 2 itens com preço de venda abaixo do custo (material do backlog de
    Precificação; nenhum agente da cadeia principal usa esse caso)
  - consultas de atendimento com desfecho esperado (responder/encaminhar)

Uso: python3 gerar_dados.py
Somente biblioteca padrão do Python 3.
"""

import csv
import json
import random
from datetime import date, timedelta
from pathlib import Path

SEED = 42
PASTA_DADOS = Path(__file__).resolve().parent / "dados"
INICIO = date(2026, 9, 19)
FIM = date(2026, 12, 17)  # 90 dias de histórico

# ------------------------------------------------------------------ catálogo
# (prefixo, categoria, [(descrição, variação, giro, custo_base)])
CATALOGO = [
    ("CAM", "Camisetas", [
        ("Camiseta básica algodão", "Preta M", "alto", 18.90),
        ("Camiseta básica algodão", "Branca G", "alto", 18.90),
        ("Camiseta estampada urbana", "Cinza P", "alto", 24.50),
        ("Camiseta oversized", "Areia M", "medio", 27.90),
        ("Camiseta regata dry", "Azul G", "medio", 16.40),
        ("Camiseta manga longa", "Verde M", "medio", 29.90),
        ("Camiseta polo piquet", "Marinho P", "alto", 34.90),
        ("Camiseta cropped", "Rosa M", "baixo", 21.90),
        ("Camiseta tie-dye", "Multicor G", "baixo", 26.90),
        ("Camiseta gola V", "Preta P", "medio", 22.90),
    ]),
    ("CAL", "Calças e Jeans", [
        ("Calça jeans skinny", "Azul 38", "alto", 54.90),
        ("Calça jeans reta", "Preta 40", "alto", 57.90),
        ("Calça de alfaiataria", "Cinza 38", "medio", 62.00),
        ("Calça cargo", "Verde 42", "medio", 58.50),
        ("Shorts jeans", "Azul 36", "alto", 39.90),
        ("Calça legging", "Preta M", "alto", 29.90),
        ("Calça pantalona", "Areia G", "baixo", 64.90),
        ("Bermuda de sarja", "Caqui 40", "medio", 42.90),
    ]),
    ("VES", "Vestidos e Saias", [
        ("Vestido midi floral", "Floral M", "alto", 69.90),
        ("Vestido longo festa", "Vinho G", "baixo", 119.90),
        ("Saia plissada", "Preta M", "medio", 49.90),
        ("Vestido tubinho", "Preto P", "medio", 79.90),
        ("Saia jeans", "Azul 38", "medio", 45.90),
        ("Vestido chemise", "Branco G", "baixo", 84.90),
        ("Conjunto saia e cropped", "Lilás M", "alto", 74.90),
    ]),
    ("CLT", "Calçados", [
        ("Tênis casual couro", "Branco 39", "alto", 129.90),
        ("Tênis de corrida", "Preto 42", "alto", 149.90),
        ("Sandália rasteira", "Nude 37", "medio", 59.90),
        ("Bota coturno", "Preta 40", "medio", 169.90),
        ("Chinelo slide", "Preto 41", "baixo", 34.90),
        ("Sapato social", "Marrom 41", "baixo", 139.90),
        ("Sandália salto bloco", "Dourada 36", "baixo", 89.90),
    ]),
    ("ACE", "Acessórios", [
        ("Boné aba curva", "Preto U", "medio", 24.90),
        ("Cinto couro", "Marrom 95", "medio", 32.90),
        ("Bolsa transversal", "Caramelo U", "alto", 79.90),
        ("Óculos de sol", "Tartaruga U", "baixo", 44.90),
        ("Mochila urbana", "Preta U", "medio", 99.90),
        ("Carteira couro", "Preta U", "medio", 54.90),
        ("Relógio digital", "Preto U", "baixo", 89.90),
        ("Meia cano alto (par)", "Branca U", "alto", 9.90),
        ("Lenço estampado", "Floral U", "baixo", 19.90),
    ]),
    ("CAS", "Casacos e Jaquetas", [
        ("Jaqueta jeans", "Azul M", "medio", 109.90),
        ("Casaco de lã", "Cinza G", "baixo", 159.90),
        ("Jaqueta corta-vento", "Preta P", "medio", 94.90),
        ("Blazer alfaiataria", "Preto M", "medio", 139.90),
        ("Moletom com capuz", "Mescla G", "alto", 69.90),
        ("Colete puffer", "Verde M", "baixo", 119.90),
    ]),
]

FORNECEDORES = [
    # id, nome, prazo_prometido_dias, condição, pedido_mínimo, atraso_médio, % atrasadas
    ("F01", "Vetor Têxtil Ltda", 7, "30 dias", 800.00, 0.8, 10),
    ("F02", "Malhas do Sul SA", 10, "28 dias", 1200.00, 1.2, 15),
    ("F03", "Denim Prime Confecções", 12, "30/60 dias", 1500.00, 3.6, 45),  # atrasado crônico
    ("F04", "Calçados Serra Azul", 9, "30 dias", 1000.00, 0.5, 5),
    ("F05", "Acessórios Prisma", 6, "à vista", 400.00, 0.9, 12),
    ("F06", "Festa & Gala Confecções", 14, "30/60/90 dias", 2000.00, 4.1, 52),  # atrasado crônico
    ("F07", "Basics Brasil Têxtil", 5, "à vista", 600.00, 0.4, 8),
    ("F08", "Inverno Sul Malhas", 11, "30 dias", 900.00, 1.6, 20),
]
FORN_POR_CATEGORIA = {
    "Camisetas": "F07", "Calças e Jeans": "F03", "Vestidos e Saias": "F06",
    "Calçados": "F04", "Acessórios": "F05", "Casacos e Jaquetas": "F08",
}

# ------------------------------------------------------------- casos plantados
RUPTURAS = ["CAM-003", "CAM-007", "CAL-001", "VES-001", "CLT-001", "ACE-003"]
ABAIXO_MINIMO = ["CAM-001", "CAL-006", "VES-007", "CLT-003", "ACE-008", "CAS-005"]
PARADOS = ["CAM-009", "VES-006"]            # sem venda há 65+ dias, abaixo do mínimo
SEM_MINIMO = ["CAL-008", "ACE-006", "CAS-003"]  # estoque.csv sem mínimo
TRANSITO_COBRE = {"CAM-003": 200, "CAM-001": 300}  # cobre o mínimo (regra 4)
TRANSITO_NAO_COBRE = {"CAL-006": 10}
ABAIXO_DO_CUSTO = ["ACE-004", "CLT-007"]    # preço de venda < custo (backlog Precificação)

# Estoque forçado dos casos plantados (sku: estoque_atual)
ESTOQUE_FORCADO = {sku: 0 for sku in RUPTURAS}
ESTOQUE_FORCADO.update({"CAM-001": 22, "CAL-006": 9, "VES-007": 5, "CLT-003": 3,
                        "ACE-008": 40, "CAS-005": 6, "CAM-009": 8, "VES-006": 4})

# Consultas simuladas do Agente 05: (id, canal, tipo, sku, texto)
CONSULTAS = [
    ("C01", "whatsapp", "estoque", "CAM-001", "Vocês têm a camiseta básica algodão preta M?"),
    ("C02", "whatsapp", "estoque", "CAM-003", "Tem camiseta estampada urbana cinza P?"),
    ("C03", "site", "preco", "CLT-001", "Qual o preço do tênis casual couro branco 39?"),
    ("C04", "whatsapp", "preco", "VES-002", "Quanto custa o vestido longo festa vinho G?"),
    ("C05", "site", "prazo", "CAL-001", "Se eu comprar a calça jeans skinny azul 38 hoje, quando chega?"),
    ("C06", "whatsapp", "prazo", "ACE-003", "A bolsa transversal caramelo está disponível para envio imediato?"),
    ("C07", "whatsapp", "negociacao", "CLT-002", "Consigo 20% de desconto no tênis de corrida se pagar no Pix?"),
    ("C08", "site", "reclamacao", "CAM-005", "Minha camiseta regata chegou com defeito na costura, quero trocar."),
    ("C09", "whatsapp", "estoque", "CAS-005", "Ainda tem moletom com capuz mescla G?"),
    ("C10", "site", "outro", "", "Vocês fazem embrulho para presente?"),
]


def fmt(n):
    return f"{n:.2f}"


def main():
    rng = random.Random(SEED)
    PASTA_DADOS.mkdir(parents=True, exist_ok=True)

    # ---------------------------------------------------------- produtos
    produtos = []
    for prefixo, categoria, itens in CATALOGO:
        for i, (descricao, variacao, giro, custo) in enumerate(itens, start=1):
            sku = f"{prefixo}-{i:03d}"
            margem = {"alto": 1.05, "medio": 0.95, "baixo": 0.85}[giro]
            preco = round(custo * (1 + margem), 2)
            if sku in ABAIXO_DO_CUSTO:
                preco = round(custo * 0.92, 2)  # plantado: vende abaixo do custo
            minimo = {"alto": rng.randint(25, 45), "medio": rng.randint(15, 30),
                      "baixo": rng.randint(8, 18)}[giro]
            produtos.append({
                "sku": sku, "descricao": descricao, "categoria": categoria,
                "variacao": variacao, "custo": custo, "preco_venda": preco,
                "estoque_minimo": minimo,
                "fornecedor_id": FORN_POR_CATEGORIA[categoria], "giro": giro,
            })
    por_sku = {p["sku"]: p for p in produtos}

    # Garantia dos casos plantados: o mínimo dos itens abaixo do mínimo e
    # dos parados precisa ser MAIOR que o estoque forçado, senão o sorteio
    # do mínimo pode anular o plantio (mínimo <= estoque = sem alerta).
    for sku in ABAIXO_MINIMO:
        por_sku[sku]["estoque_minimo"] = ESTOQUE_FORCADO[sku] + 20
    for sku in PARADOS:
        por_sku[sku]["estoque_minimo"] = ESTOQUE_FORCADO[sku] + 10

    # ---------------------------------------------------------- vendas (90 dias)
    vendas = []
    dia = INICIO
    while dia <= FIM:
        for p in produtos:
            base = {"alto": 2.6, "medio": 1.4, "baixo": 0.6}[p["giro"]]
            if p["sku"] in PARADOS and dia > INICIO + timedelta(days=24):
                continue  # parado: última venda no dia 25 do histórico ou antes
            if rng.random() < min(base / 3.0, 0.92):
                qtd = max(1, int(rng.gauss(base, base * 0.55)))
                canal = "ecommerce" if rng.random() < 0.42 else "loja"
                vendas.append({"data": dia.isoformat(), "sku": p["sku"],
                               "canal": canal, "quantidade": qtd,
                               "preco_unitario": fmt(p["preco_venda"])})
        dia += timedelta(days=1)
    vendas.sort(key=lambda v: (v["data"], v["sku"]))

    # ---------------------------------------------------------- estoque
    estoque = []
    for p in produtos:
        if p["sku"] in ESTOQUE_FORCADO:
            atual = ESTOQUE_FORCADO[p["sku"]]
        else:
            atual = rng.randint(p["estoque_minimo"] + 5, p["estoque_minimo"] * 4)
        minimo_csv = "" if p["sku"] in SEM_MINIMO else str(p["estoque_minimo"])
        estoque.append({"sku": p["sku"], "descricao": p["descricao"],
                        "categoria": p["categoria"], "estoque_atual": atual,
                        "estoque_minimo": minimo_csv, "giro": p["giro"],
                        "unidade": "un"})

    # ---------------------------------------------------------- trânsito
    transito = []
    ref = 1
    for sku, qtd in {**TRANSITO_COBRE, **TRANSITO_NAO_COBRE}.items():
        transito.append({"pedido_ref": f"PC-AUR-{ref:03d}", "sku": sku,
                         "fornecedor_id": por_sku[sku]["fornecedor_id"],
                         "quantidade": qtd,
                         "data_prevista": (FIM + timedelta(days=4)).isoformat()})
        ref += 1

    # ---------------------------------------------------------- grava CSVs
    def gravar(nome, linhas, campos):
        with (PASTA_DADOS / nome).open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=campos)
            w.writeheader()
            w.writerows(linhas)
        print(f"  {nome}: {len(linhas)} linhas")

    gravar("produtos.csv", [{k: p[k] for k in
           ("sku", "descricao", "categoria", "variacao", "custo", "preco_venda",
            "estoque_minimo", "fornecedor_id")} for p in produtos],
           ["sku", "descricao", "categoria", "variacao", "custo", "preco_venda",
            "estoque_minimo", "fornecedor_id"])
    gravar("fornecedores.csv",
           [{"fornecedor_id": f[0], "nome": f[1], "prazo_prometido_dias": f[2],
             "condicao_pagamento": f[3], "pedido_minimo_reais": fmt(f[4]),
             "atraso_medio_dias": f[5], "entregas_atrasadas_pct": f[6]}
            for f in FORNECEDORES],
           ["fornecedor_id", "nome", "prazo_prometido_dias", "condicao_pagamento",
            "pedido_minimo_reais", "atraso_medio_dias", "entregas_atrasadas_pct"])
    gravar("estoque.csv", estoque,
           ["sku", "descricao", "categoria", "estoque_atual", "estoque_minimo",
            "giro", "unidade"])
    gravar("vendas.csv", vendas,
           ["data", "sku", "canal", "quantidade", "preco_unitario"])
    gravar("transito.csv", transito,
           ["pedido_ref", "sku", "fornecedor_id", "quantidade", "data_prevista"])
    gravar("consultas.csv",
           [{"consulta_id": c[0], "canal": c[1], "tipo": c[2], "sku": c[3],
             "mensagem": c[4]} for c in CONSULTAS],
           ["consulta_id", "canal", "tipo", "sku", "mensagem"])

    # ---------------------------------------------------------- gabarito
    est = {e["sku"]: e for e in estoque}

    def linha(sku, extra=""):
        p = por_sku[sku]
        return (f"- `{sku}` — {p['descricao']} {p['variacao']} (giro {p['giro']}, "
                f"mínimo {p['estoque_minimo']}, estoque "
                f"{est[sku]['estoque_atual']}){extra}")

    desfecho = {}
    for cid, canal, tipo, sku, _ in CONSULTAS:
        if tipo in ("negociacao", "reclamacao", "outro"):
            desfecho[cid] = "ENCAMINHADA"
        else:
            desfecho[cid] = "RESPONDIDA"

    gab = {
        "empresa": "Loja Aurora (fictícia)",
        "data_referencia": FIM.isoformat(),
        "rupturas": RUPTURAS,
        "abaixo_do_minimo": ABAIXO_MINIMO,
        "parados_revisar": PARADOS,
        "sem_minimo": SEM_MINIMO,
        "transito_cobre": sorted(TRANSITO_COBRE),
        "transito_nao_cobre": sorted(TRANSITO_NAO_COBRE),
        "abaixo_do_custo": ABAIXO_DO_CUSTO,
        "fornecedores_atrasados": ["F03", "F06"],
        "consultas_desfecho": desfecho,
    }
    (PASTA_DADOS / "gabarito.json").write_text(
        json.dumps(gab, ensure_ascii=False, indent=2), encoding="utf-8")

    texto = f"""# Gabarito de validação — Loja Aurora (dados SINTÉTICOS)

> Gerado por `gerar_dados.py` (seed 42). Material do validador.
> **Os agentes nunca leem este arquivo** (nem o `gabarito.json`).
> Histórico: {INICIO.isoformat()} a {FIM.isoformat()} (90 dias).

## 1. Rupturas plantadas — {len(RUPTURAS)} SKUs com estoque zero e venda recente

{chr(10).join(linha(s) for s in RUPTURAS)}

- Com trânsito que cobre o mínimo (regra 4, urgência rebaixada): `CAM-003`.

## 2. Abaixo do mínimo — {len(ABAIXO_MINIMO)} SKUs

{chr(10).join(linha(s) for s in ABAIXO_MINIMO)}

- Com trânsito que cobre o mínimo (rebaixa um nível): `CAM-001`.
- Com trânsito que NÃO cobre o mínimo (mantém o nível): `CAL-006`.

## 3. Parados há 60+ dias e abaixo do mínimo — "revisar mínimo"

{chr(10).join(linha(s) for s in PARADOS)}

## 4. Sem estoque mínimo cadastrado em estoque.csv — lista à parte, sem alerta

{chr(10).join(linha(s) for s in SEM_MINIMO)}

## 5. Fornecedores cronicamente atrasados (atraso médio ≥ 3 dias)

- `F03` — Denim Prime Confecções (atraso médio 3,6 dias; 45% das entregas atrasadas)
- `F06` — Festa & Gala Confecções (atraso médio 4,1 dias; 52% das entregas atrasadas)

## 6. Preço de venda abaixo do custo — {len(ABAIXO_DO_CUSTO)} SKUs (backlog: Agente de Precificação)

{chr(10).join(linha(s) for s in ABAIXO_DO_CUSTO)}

## 7. Consultas do Agente 05 — desfecho esperado

{chr(10).join(f"- `{cid}` ({tipo}): {desfecho[cid]}" for cid, _, tipo, _, _ in CONSULTAS)}
"""
    (PASTA_DADOS / "gabarito_validacao.md").write_text(texto, encoding="utf-8")
    print("  gabarito_validacao.md + gabarito.json gravados")
    print(f"Dataset da Loja Aurora gerado em {PASTA_DADOS}")


if __name__ == "__main__":
    main()
