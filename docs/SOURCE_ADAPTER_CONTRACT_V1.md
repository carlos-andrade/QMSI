# QMSI — CONTRATO DE ADAPTADOR DE FONTE V1

**Estado:** especificação normativa; nenhum adaptador WIN de fornecedor está aprovado.  
**Mercado inicial:** futuro de Mini-Índice B3 (WIN).  
**Granularidade primária:** negócio individual executado.  
**Contrato canônico:** `src/qmsi/tick_contract.py`.

## 1. Objetivo e limite

Definir o que um adaptador de fonte deve demonstrar antes de converter um arquivo ou fluxo externo em `TickEvent`. O adaptador é uma fronteira semântica, não um simples parser de colunas.

A existência de um layout ou de um arquivo com preços não comprova que ele contenha negócios individuais, timestamps por execução, identidade de negócio, agressor ou direitos de uso suficientes.

O adaptador não pode:
- transformar barras ou agregados diários em eventos sintéticos;
- inferir agressor a partir de variação de preço, OHLC ou posição na fila;
- fabricar trade_id, sequence_number, receive_timestamp ou event_action;
- presumir unidade de quantidade, escala de preço, timezone ou semântica de sequência;
- descartar correções, cancelamentos ou registros desconhecidos silenciosamente;
- alterar, sobrescrever ou mover o arquivo bruto de origem.

## 2. Evidências obrigatórias antes da implementação

Um adaptador só pode ser aprovado após existir um dossiê versionado contendo:

1. **Identidade da fonte:** entidade, produto, versão do layout, endpoint/arquivo e referência documental.
2. **Direitos:** custo, licença, autorização do método de aquisição, retenção, armazenamento, processamento, backtesting e redistribuição.
3. **Granularidade:** evidência de que cada registro representa uma execução individual, não candle, resumo ou atualização agregada.
4. **Instrumento:** regra documentada para identificar WIN e o vencimento efetivamente negociado.
5. **Tempo:** significado do timestamp, timezone, precisão, relógio de referência e política para timestamps iguais.
6. **Ordenação:** escopo e semântica de sequence_number, se existir; regra de ordenação alternativa se não existir.
7. **Identidade:** escopo e garantias de unicidade de trade_id, se existir.
8. **Quantidade e preço:** unidade, escala, precisão e regras de arredondamento.
9. **Agressor:** taxonomia e método de classificação documentados, ou ausência explícita.
10. **Revisões:** semântica de correções/cancelamentos, referência ao evento original e ordem de aplicação.
11. **Captura:** significado e disponibilidade de receive_timestamp; distinção entre event-time e receive-time.
12. **Fixture:** amostra autorizada e não sensível, preservada com hash, mais testes reproduzíveis.

Se qualquer item essencial for desconhecido, a capacidade correspondente deve permanecer `UNKNOWN` ou `UNAVAILABLE`; não preencher por convenção.

## 3. Mapeamento para TickEvent

| Campo canônico | Regra de mapeamento |
|---|---|
| event_timestamp | Timestamp da execução definido pela fonte; converter para UTC sem perder o valor original no RAW. |
| symbol | Identificador canônico do instrumento, com tabela de mapeamento versionada. |
| contract | Vencimento negociado real; nunca substituir por símbolo contínuo ajustado. |
| price | Decimal exato na escala documentada; não usar float intermediário. |
| quantity | Decimal positivo na unidade documentada; unidade permanece no perfil/manifesto da fonte. |
| source_id | Identificador estável da fonte e do produto/feed. |
| trade_id | Preencher somente se a fonte fornecer identidade com escopo documentado. |
| sequence_number | Preencher somente se a semântica e o escopo forem documentados. |
| aggressor_side | BUY/SELL somente com classificação documentada; caso contrário UNKNOWN. |
| aggressor_method | Identificador versionado do método efetivamente fornecido. |
| receive_timestamp | Instante de recepção/captura medido pela infraestrutura; não copiar event_timestamp. |
| event_action | TRADE/CORRECTION/CANCEL somente após mapear a semântica da fonte. |
| reference_trade_id | Referência de evento original exigida para correção/cancelamento. |
| raw_payload_reference | Referência estável ao arquivo/registro bruto preservado. |

O contrato atual exige preço e quantidade positivos também para eventos de correção/cancelamento. Se a fonte representar cancelamento sem preço/quantidade, o adaptador não deve contornar a validação: primeiro será necessária uma evolução explícita e testada do modelo canônico, preservando o significado do evento original.

## 4. Perfil semântico obrigatório da fonte

Cada adaptador deverá publicar um perfil imutável, versionado e revisável, com pelo menos:

- source_id, source_name, product, schema_version e adapter_version;
- instrumento e regra de identificação do contrato;
- granularity: TRADE, BAR ou DAILY_AGGREGATE;
- source_timezone e timestamp_semantics;
- timestamp_precision e tie_break_rule;
- trade_id_scope e uniqueness_guarantee;
- sequence_scope, reset_policy e contiguity_guarantee;
- price_unit, price_scale, quantity_unit e quantity_scale;
- aggressor_capability e aggressor_method;
- correction_cancel_capability e reconciliation_policy;
- receive_timestamp_capability e capture_clock;
- rights_status, license_reference e allowed_operations;
- limitações conhecidas e referências de evidência.

Capacidades não comprovadas devem ser explicitamente marcadas como desconhecidas. O perfil descreve a fonte; não substitui o manifesto de cada lote.

## 5. Política de identidade, ordenação e duplicidade

- Não deduplicar usando apenas timestamp, preço e quantidade.
- Se trade_id tiver unicidade apenas por sessão, a chave de deduplicação deve incluir a sessão e o escopo documentado.
- Se sequence_number reiniciar por contrato ou sessão, a chave deve refletir esse escopo.
- Gaps numéricos não significam perda até que a fonte documente sequência contígua e sua política de emissão.
- Timestamps iguais exigem sequência válida ou regra de desempate comprovada; ordem de arquivo, por si só, não prova ordem de execução.
- Registros conflitantes com a mesma identidade devem ir para quarentena, nunca ser escolhidos silenciosamente.

## 6. Correções e cancelamentos

Correções e cancelamentos são eventos de negócio, não duplicidades comuns. Antes de processar a fita, a política específica deve definir:

1. como identificar o evento original;
2. se a revisão substitui integralmente ou altera campos;
3. como ordenar revisões concorrentes;
4. se o cancelamento é terminal ou pode ser revertido;
5. como tratar referência ausente ou desconhecida;
6. como reconstruir o estado válido em cada instante de decisão;
7. como preservar a trilha imutável de eventos e revisões.

Até que a política esteja demonstrada, qualquer lote com CORRECTION/CANCEL não reconciliado deve ser bloqueado para os canais. O bloqueio atual em `event_integrity.py` é intencional.

## 7. Pipeline normativo

1. Preservar o arquivo/payload bruto, sem transformação.
2. Calcular SHA-256 e tamanho; criar manifesto do lote.
3. Validar direitos e perfil semântico da fonte.
4. Fazer parsing determinístico para registros intermediários, mantendo referência de origem por registro.
5. Mapear campos para `TickEvent` sem inferência.
6. Aplicar política de identidade, ordenação e reconciliação.
7. Associar eventos a calendário versionado e produzir `SessionScopedTickEvent`.
8. Executar integridade pré-cálculo.
9. Produzir relatório de aceitação/rejeição, cobertura de campos, quarentena e limitações.
10. Somente então permitir cálculo de canais e snapshot.

Cada etapa deve ser reproduzível a partir do RAW, manifesto, perfil, calendário e versão de código.

## 8. Testes mínimos do adaptador

- parsing de registros válidos e inválidos;
- conversão de timezone, precisão e timestamps iguais;
- valores decimais e unidades;
- identificação de contrato/vencimento;
- trade_id duplicado e ausência de ID;
- sequência por escopo, reset e gaps;
- agressor BUY/SELL/UNKNOWN e método;
- correção/cancelamento e referências inválidas;
- preservação de payload bruto;
- determinismo de parsing e serialização;
- rejeição de barras/agregados como TRADE;
- manifesto/hash e fixture autorizada;
- integração com calendário e gate de integridade;
- teste de replay sem dados posteriores ao instante de decisão.

Fixtures sintéticas verificam lógica. Pelo menos uma fixture autorizada baseada em amostra real é necessária para declarar compatibilidade com a fonte.

## 9. Estado WIN em 2026-12-13

A auditoria `docs/B3_SOURCE_AUDIT_QMSI_2026-12-12.md` não identificou no acervo B3 auditado uma fonte gratuita e autorizada de negócios individuais WIN. BDI, relatórios EOD e agregados não atendem à granularidade tick. Produtos pagos e fontes de terceiros permanecem excluídos pela decisão de governança atual.

Portanto:
- não existe adaptador B3 WIN aprovado;
- não iniciar parser baseado em cabeçalhos presumidos;
- não criar coletor automático nem contornar restrições de aquisição;
- não usar BDI diário como tick;
- manter o contrato canônico e os testes sintéticos independentes de fornecedor;
- reabrir a integração somente quando houver arquivo/fonte concreta e evidência documental suficiente.

## 10. Critério de aprovação

Um adaptador será considerado aprovado somente quando o perfil semântico, direitos, fixture real autorizada, mapeamento, reconciliação, manifesto, testes e relatório de limitações estiverem versionados e revisados. A aprovação do parser não equivale à validação estatística do QMSI nem à comprovação de vantagem de mercado.
