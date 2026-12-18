# Resultado da validação — Agente 01 (Ruptura) · Varejo

Data: 18/12/2026 · Base: Loja Aurora (dados sintéticos, seed 42) · Validador: `validacao/validar_agente_01.py` (independente, não importa o código do agente)

## Resultado contra o gabarito

- **Rupturas: 6/6 encontradas, 0 inventadas** — CAM-003, CAM-007, CAL-001, VES-001, CLT-001, ACE-003
- **Abaixo do mínimo: 6/6 alertados** — CAM-001, CAL-006, VES-007, CLT-003, ACE-008, CAS-005
- Distribuição final dos 12 alertas: CRÍTICA 5 · ALTA 3 · MÉDIA 2 · BAIXA 2
- Regra 4 (trânsito que cobre o mínimo) conferida nos 2 casos plantados: CAM-003 rebaixada CRÍTICA→ALTA; CAM-001 rebaixada com anotação "em trânsito"; CAL-006 (trânsito insuficiente) manteve o nível
- Regra 5: CAM-009 e VES-006 em "revisar mínimo", sem urgência ✔
- Sem mínimo cadastrado: CAL-008, ACE-006, CAS-003 na lista à parte, sem alerta ✔
- Conjuntos por nível do relatório idênticos ao recálculo independente do validador

## Critérios universais

- Repetibilidade: duas rodadas com saída byte a byte idêntica ✔
- Falha limpa: sem `transito.csv`, o agente parou (exit 2), nomeou o arquivo e não gerou relatório ✔
- Fronteira: o relatório não sugere compra nem contata fornecedor ✔

## Veredito

**Agente 01 aprovado, sem divergências.**
