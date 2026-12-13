# Contrato de snapshots sincronizados — V1

**Estado:** implementação inicial e testes sintéticos adicionados; ainda sem replay real do WIN.
**Módulo:** `src/qmsi/validation/synchronized_snapshot.py`
**Testes:** `tests/test_synchronized_snapshot.py`

## Objetivo

Consolidar os outputs P/F/V/L/R em instantes de decisão comuns, mantendo explícitos os diferentes horizontes de cálculo. A sincronização é temporal e de proveniência; não obriga todos os canais a usar a mesma janela.

## Contrato por canal

Cada `ChannelSnapshot` regista:
- canal P/F/V/L/R;
- timestamp UTC da decisão;
- timestamp do último negócio consumido;
- timestamp de receção do último negócio, quando disponível;
- fonte, símbolo, contrato, sessão e versão do calendário;
- tipo de janela: `TRADE_COUNT`, `CLOCK_TIME` ou `SESSION_TO_DATE`;
- início/fim da janela;
- número de eventos e hash dos parâmetros;
- features numéricas, com `None` para feature indefinida;
- estado `AVAILABLE` ou `UNAVAILABLE`.

Um snapshot disponível exige ao menos um evento, timestamp do último evento e feature. Um snapshot indisponível não pode carregar features ou contagem de eventos.

## Regras causais e de integridade

1. Evento, receção e fim da janela não podem ultrapassar o instante de decisão.
2. Todos os canais de um snapshot partilham decisão, símbolo, contrato, fonte, sessão e versão do calendário.
3. Um canal aparece no máximo uma vez por snapshot.
4. Um conjunto de snapshots usado como matriz mantém o mesmo escopo e timestamps únicos/crescentes.
5. Ausência nunca é convertida em zero. Features indefinidas viram NaN na matriz.
6. Janelas diferentes permanecem identificadas; não se presume equivalência de lookback.
7. Replay estrito exige `receive_timestamp` em todos os canais disponíveis. Sem esse campo, é possível estudar causalidade por event-time, mas não afirmar que a informação estava disponível em tempo real naquele instante.
8. O hash de parâmetros é metadado de reprodutibilidade; o produtor deve calcular e versionar o conteúdo canônico usado.

## API

- `ChannelSnapshot`: output auditável de um canal em um instante.
- `SynchronizedSnapshot`: agrega canais com escopo idêntico.
- `snapshots_to_frame(..., require_receive_time=False)`: constrói DataFrame UTC com colunas `P.feature`, `F.feature`, etc.
- `require_receive_time=True`: bloqueia replay sem timestamp de receção.

A matriz resultante pode ser entregue a `calculate_pairwise_dependence`. O módulo não calcula correlações, não preenche dados, não cria amplitudes e não estima probabilidades.

## Limites

O contrato não prova que o stream esteja completo, que o timestamp da fonte seja correto, nem que os dados estejam autorizados. Isso continua responsabilidade do adapter, manifesto, auditoria de feed e reconciliação. Testes sintéticos validam invariantes do contrato, não a qualidade de dados reais.

## Compatibilidade do WINZ26 disponível no repositório B3

Foi inspecionado o conjunto `ativos/derivativos/WINZ26/data` do repositório B3. Ele contém:
- `WINZ26_BDI_NEGOCIOS_EOD.csv`: 9 observações esparsas entre 2025-08-14 e 2026-11-25;
- `WINZ26_BDI_POSICOES_ABERTAS.csv`: 4 observações separadas;
- manifesto que declara transcrição de texto indexado dos PDFs oficiais, sem download nem rechecagem dos binários;
- todos os registros com status `INDEXED_PDF_TEXT_NOT_BINARY_RECHECKED`.

**Decisão de elegibilidade:** esse conjunto não é adequado para alimentar os canais intradiários P/F/V/L/R nem para construir snapshots de trades. Não contém timestamp por negócio, sequência intradiária, agressor, nem livro de ofertas. O próprio README B3 classifica o extrato como amostra esparsa, não série diária completa.

O CSV EOD pode servir, após rechecagem dos PDFs binários e validação semântica, para um estudo diário separado de OHLC/ajuste/quantidade/volume. Não deve ser misturado ao contrato tick nem usado para afirmar Cumulative Delta, agressão, VWAP intradiária ou absorção. Posições em aberto permanecem em tabela/grão separado.

**Resultado:** o WINZ26 foi localizado e auditado quanto à estrutura declarada, mas não foi ingerido no motor intradiário. Nenhuma estatística empírica do QMSI foi calculada com esse conjunto.

Fonte no repositório B3:
- `ativos/derivativos/WINZ26/README.md`
- `ativos/derivativos/WINZ26/data/manifest_WINZ26_BDI_2026-12-12.json`
- `ativos/derivativos/WINZ26/data/WINZ26_BDI_NEGOCIOS_EOD.csv`
- `ativos/derivativos/WINZ26/data/WINZ26_BDI_POSICOES_ABERTAS.csv`
- `ativos/derivativos/WINZ26/evidence/AUDITORIA_COBERTURA_2026-12-12.md`
- `ativos/derivativos/WINZ26/evidence/PROVENIENCIA_AMOSTRA_BDI_2026-12-12.md`
