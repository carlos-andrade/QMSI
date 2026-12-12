# QMSI — Manifesto de proveniência de lote V1

**Estado:** contrato de software implementado; ainda não ligado a uma aquisição real.  
**Escopo:** registrar a proveniência e permitir verificar a integridade de um arquivo bruto.

## Objetivo

Cada lote bruto deve ter um manifesto imutável que permita identificar a origem declarada, método de aquisição, instrumento, contrato, granularidade, intervalo temporal, versão de schema/código/calendário, tamanho, quantidade de registros e hash SHA-256.

O manifesto não transforma uma declaração em evidência. Em particular, `rights_status=APPROVED` só pode ser usado quando houver referência documental específica em `license_terms_reference`. O código valida a presença dessa referência, mas não julga juridicamente sua suficiência.

## Campos e semântica

- `batch_id`: identificador único do lote.
- `source_id`, `source_name`: identificadores da origem.
- `acquisition_method`: método efetivamente usado; não presumir coleta automatizada.
- `raw_file_reference`: referência relativa/local ao arquivo bruto preservado.
- `instrument`, `contract`: instrumento e vencimento efetivo; não usar série contínua como contrato.
- `granularity`: `TRADE`, `BAR` ou `DAILY_AGGREGATE`. Granularidades não são intercambiáveis.
- `source_timezone`: zona declarada da fonte.
- `period_start`, `period_end`, `acquired_at`: timestamps com timezone; serializados em UTC.
- `raw_sha256`, `raw_size_bytes`: integridade do arquivo original.
- `record_count`: quantidade de registros declarada pelo processo de aquisição.
- `schema_version`, `code_version`, `calendar_version`: versões usadas.
- `rights_status`: `UNKNOWN`, `REVIEW_REQUIRED`, `APPROVED` ou `RESTRICTED`.
- `license_terms_reference`: referência à documentação que sustenta o status de direitos.
- `allowed_operations`: operações documentadas como permitidas, sem inferência pelo software.

## Regras

1. O arquivo bruto não deve ser alterado após o cálculo do hash.
2. Uma correção deve gerar novo lote ou nova versão rastreável, nunca sobrescrever silenciosamente o original.
3. O SHA-256 e o tamanho devem ser verificados antes do processamento.
4. `TRADE`, `BAR` e `DAILY_AGGREGATE` devem permanecer identificados; não converter agregados diários em eventos sintéticos.
5. O manifesto registra metadados; não valida a semântica dos campos nem a cobertura do arquivo.
6. Não atribuir `APPROVED` sem referência documental verificável e revisão humana.
7. A existência do manifesto não autoriza aquisição, armazenamento, redistribuição ou backtesting.

## Estado e limites

A implementação usa somente a biblioteca padrão do Python e possui testes unitários sintéticos. Ainda não existe integração com adapter B3, parser, armazenamento RAW ou pipeline de aquisição. O manifesto não prova que o lote está completo, que o conteúdo corresponde ao WIN declarado ou que a fonte permite o uso pretendido.

## Próxima etapa

Quando existir arquivo real cuja aquisição e uso estejam autorizados, gerar o manifesto, verificar o arquivo bruto e validar a correspondência entre granularidade declarada e conteúdo observado antes de qualquer transformação.
