# QMSI — Contrato de decisão multi-label V1

## Escopo

Este módulo implementa somente o contrato de agregação de evidências dos seis estados. Não calcula preço, fluxo, volatilidade, thresholds ou probabilidades. Os critérios e observáveis são especificados em [MULTILABEL_STATE_OBSERVABLES_V1.md](../../../docs/MULTILABEL_STATE_OBSERVABLES_V1.md).

## Semântica

Cada estado é avaliado independentemente:
- `TRUE`: todos os critérios obrigatórios foram satisfeitos;
- `FALSE`: pelo menos um critério obrigatório foi explicitamente não satisfeito;
- `UNAVAILABLE`: nenhum critério falhou, mas falta evidência necessária;
- `AMBIGUOUS`: nenhum critério falhou, mas ao menos um critério é ambíguo.

A precedência é local à conjunção de critérios de um estado: `FALSE` > `AMBIGUOUS` > `UNAVAILABLE` > `TRUE`. Não existe precedência entre estados. É permitido que continuidade, desaceleração, absorção, exaustão, transição e reversão sejam simultaneamente TRUE.

## Proveniência

`MultiLabelStateResult` exige timestamp UTC, horizonte, sessão, contrato, versão/hash do dataset, hash da configuração experimental, versão dos critérios e exatamente uma decisão por estado. O resultado não pode ser confundido com um score nem com probabilidade calibrada.

## Limites

O módulo não afirma que critérios econômicos estejam aprovados. As decisões devem ser construídas a partir de `CriterionEvidence` calculadas por componentes causais e auditáveis. Até que esses componentes existam, o estado correto é UNAVAILABLE, não FALSE.

Testes usam fixtures sintéticas e verificam sobreposição, ausência, ambiguidade, validação de proveniência e determinismo de agregação. Não há validação WIN.
