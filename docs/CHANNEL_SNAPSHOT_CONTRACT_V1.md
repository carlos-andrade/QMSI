# QMSI — Contrato de Snapshot Sincronizado dos Canais — V1

**Data:** 2026-12-13  
**Estado:** contrato implementado parcialmente no módulo `qmsi.validation.snapshot`; testes sintéticos publicados. A integração automática com os cinco calculadores e a validação com feed WIN real permanecem pendentes.  
**Objetivo:** definir uma observação sincronizada P/F/V/L/R em um instante de decisão, sem apagar as diferenças legítimas entre as janelas.

## 1. Princípio

Um snapshot representa o que o motor poderia conhecer em um instante de decisão (t_k). Todos os canais devem referir-se ao mesmo (t_k), instrumento, contrato, sessão, fonte e versão de calendário. Isso **não** obriga todos os canais a usar o mesmo lookback.

Cada canal mantém seu próprio tipo de janela:
- P: TRADE_COUNT;
- F: TRADE_COUNT;
- V: TRADE_COUNT;
- R: CLOCK_TIME;
- L: SESSION_CUMULATIVE.

A igualdade do timestamp final não significa igualdade de exposição temporal.

## 2. Relógios e causalidade

Devem ser separados:

- `event_timestamp`: quando o negócio ocorreu na origem;
- `receive_timestamp`: quando o evento foi recebido pelo sistema consumidor;
- `decision_timestamp`: instante em que o snapshot é considerado disponível para decisão.

Regras:
1. Nenhum evento pode ter `event_timestamp > decision_timestamp`.
2. Para replay operacional estrito, nenhum evento consumido pode ter `receive_timestamp > decision_timestamp`.
3. O campo `receive_timestamp` é opcional no contrato de evento. Se faltar em qualquer evento da janela, o snapshot não pode alegar disponibilidade temporal integral verificada.
4. Dados sem timestamps de recepção suficientes podem ser usados em pesquisa com base em tempo de evento, mas devem ser rotulados `EVENT_TIME_ONLY`; não demonstram o que era efetivamente conhecido pelo sistema em tempo real.
5. Se o maior `receive_timestamp` conhecido exceder o instante de decisão, o snapshot é inválido para esse instante.
6. Não deslocar valores para frente, não usar interpolação futura e não preencher ausência com zero.

### 2.1 Níveis de evidência de disponibilidade

| Estado | Condição | Interpretação |
|---|---|---|
| RECEIVE_TIME_VERIFIED | Todos os eventos da janela possuem receive_timestamp e o maior não excede decision_timestamp | Disponibilidade temporal observada para todos os eventos incluídos |
| EVENT_TIME_ONLY | Um ou mais receive_timestamp ausentes, mas todos os event_timestamp são anteriores ou iguais à decisão | Causalidade por tempo de ocorrência; disponibilidade real não comprovada |
| UNAVAILABLE | Dados insuficientes, janela incompleta ou violação temporal | Não produzir feature para o snapshot |

RECEIVE_TIME_VERIFIED não prova ausência de negócios perdidos no feed. Completude de sequência e integridade de aquisição são controles separados.

## 3. Estrutura lógica

Cada linha de snapshot contém:

### 3.1 Identidade global

- `snapshot_id`: identificador determinístico ou UUID persistido;
- `decision_timestamp`: UTC, obrigatório;
- `symbol`: WIN;
- `contract`: vencimento individual, por exemplo WINZ26;
- `session_id`: sessão atribuída pelo calendário versionado;
- `calendar_version`;
- `source_id`;
- `code_version` e `schema_version`;
- `availability_basis`: estado de evidência temporal.

### 3.2 Observação por canal

Cada canal P/F/V/L/R contém:

- `channel_id`;
- `status`: AVAILABLE ou UNAVAILABLE;
- `unavailable_reason`, quando aplicável;
- `window_type`;
- `window_start_timestamp` e `window_end_timestamp`;
- `event_count`;
- `last_event_timestamp`;
- `latest_receive_timestamp`, quando disponível;
- `receive_timestamp_count`;
- `availability_basis`;
- `segment_ids` abrangidos;
- `features`, com nomes estáveis e valores tipados;
- `parameters` da janela e do cálculo;
- `feature_version`.

Para P/F/V/R, a janela deve pertencer a um único segmento CONTINUOUS, conforme os seletores atuais. L pode acumular vários segmentos CONTINUOUS da mesma sessão, excluindo eventos AUCTION segundo a regra atual; por isso, `segment_ids` de L pode conter mais de um identificador.

### 3.3 Ausência e validade

- Feature indisponível deve ser `null` acompanhada de motivo explícito; nunca zero por conveniência.
- Um canal pode estar UNAVAILABLE enquanto os demais estão AVAILABLE.
- O snapshot global só pode ser considerado completo se os canais exigidos pela experiência de pesquisa estiverem disponíveis; a política de canais obrigatórios deve ser parâmetro explícito.
- Não eliminar snapshots incompletos silenciosamente: manter status e motivo para medir cobertura.
- Não comparar snapshots de contratos, sessões, fontes ou versões de calendário diferentes como se fossem observações homogêneas.

## 4. Invariantes de validação

O validador deverá rejeitar:
1. timestamps sem timezone ou não normalizados para UTC;
2. `decision_timestamp` ausente;
3. evento final posterior à decisão;
4. `latest_receive_timestamp > decision_timestamp`;
5. contagem de receive_timestamp fora do intervalo [0, event_count];
6. estado RECEIVE_TIME_VERIFIED quando receive_timestamp_count != event_count;
7. mistura de fonte, contrato, sessão ou calendário entre canais;
8. janela com início posterior ao fim;
9. event_count incompatível com o tipo de janela;
10. features infinitas ou tipos não suportados;
11. método de agressor ausente para BUY/SELL;
12. mais de um aggressor_method na mesma janela F;
13. segmento não CONTINUOUS em P/F/V/R;
14. L sem atestação e evidência externa de completude do fluxo desde a abertura.

O contrato não deve inferir completude a partir de uma simples contagem crescente. A validação de sequence_number, lacunas, duplicidades, correções/cancelamentos e reconciliação pertence à camada de ingestão.

## 5. Comparabilidade e transformação

O snapshot preserva as features brutas e seus metadados. Não normalizar no momento da ingestão.

Qualquer transformação estatística posterior deverá:
- ser ajustada somente com dados do treino de cada fold temporal;
- registrar parâmetros e versão;
- tratar features ausentes sem imputação retrospectiva;
- respeitar o tipo e a duração efetiva da janela;
- evitar escalas dependentes do nível nominal do preço;
- manter separadas medidas de contagem, quantidade, proporção, preço e tempo.

A primeira análise deverá comparar:
1. janelas atuais sem harmonização, mas com exposição explicitamente registrada;
2. subconjunto P/R recalculado sobre os mesmos retornos e mesmas fronteiras;
3. variantes harmonizadas por tempo, se necessárias, sem substituir silenciosamente as definições originais.

## 6. Relações entre canais a preservar

- F e V compartilham quantidade por negócio; não são evidências independentes por definição.
- P e R compartilham trajetória de preços; a identidade entre RV e semivariâncias exige a mesma sequência de retornos.
- L é cumulativo desde a abertura e não deve ser comparado diretamente com uma janela recente sem controlar o horário e a exposição.
- A cobertura agressora de F mede fração de quantidade classificada, não precisão da classificação.
- HHI e maior participação de V derivam da mesma distribuição de quantidades.

## 7. Critérios de aceite para implementação

- schema versionado e tipado;
- construtor de snapshot que recebe observações de canal já calculadas;
- validação dos invariantes temporais e de identidade;
- testes para EVENT_TIME_ONLY e RECEIVE_TIME_VERIFIED;
- testes para eventos recebidos depois da decisão;
- testes para canal ausente sem conversão para zero;
- testes para L cumulativo com múltiplos segmentos;
- testes para divergência de fonte/contrato/sessão/calendário;
- fixtures sintéticas claramente identificadas;
- documentação de que testes sintéticos não validam a qualidade do feed WIN.

## 8. Limitações e decisão

Este contrato não resolve a inexistência atual de uma fonte tick WIN confirmada, não prova completude do feed e não calibra probabilidades. Define apenas como registrar e validar, sem look-ahead, o conjunto de features produzido pelos canais.

**Gate:** implementar o snapshot depois de congelar o schema e seus invariantes; somente então ligar normalização, análise de dependência e qualquer mapeamento para amplitudes.


## 9. Implementação inicial — 2026-12-13

Foi criado `src/qmsi/validation/snapshot.py` com:
- tipos explícitos para canal, estado da observação, base de disponibilidade e referência de segmento;
- observações AVAILABLE/UNAVAILABLE com motivos explícitos;
- exigência de identidade comum (fonte, símbolo, contrato, sessão e calendário) em todos os cinco canais;
- validação dos tipos de janela P/F/V/L/R e dos segmentos CONTINUOUS;
- validação temporal UTC, causalidade de event/receive timestamp e contagens de recepção;
- rejeição de features não finitas e tipos de valor não suportados;
- exigência de referência externa de evidência para L, permitindo múltiplos segmentos CONTINUOUS;
- rejeição de mais de um método de classificação de agressor em F.

Foi criado `tests/test_snapshot.py` com fixtures sintéticas para os invariantes acima. Os testes não constituem validação de dados reais da B3 nem provam completude de feed.

### Limitações ainda abertas

1. O módulo recebe observações já calculadas; ainda não chama diretamente os cinco calculadores.
2. `completeness_evidence_ref` é uma referência declarativa. O módulo não abre nem verifica o artefato de reconciliação referido.
3. `RECEIVE_TIME_VERIFIED` significa apenas que os timestamps de recepção informados para os eventos representados satisfazem o limite temporal. Não demonstra ausência de eventos perdidos.
4. A validação temporal pressupõe que `last_event_timestamp` e `latest_receive_timestamp` representem os máximos efetivos das respectivas janelas; a camada de ingestão deve garantir isso.
5. O snapshot não normaliza features, não produz amplitudes e não calcula probabilidades.

**Gate seguinte:** executar CI, revisar os resultados e depois construir um adaptador explícito entre os resultados P/F/V/L/R e `ChannelObservation`, mantendo a proveniência de cada janela.


## 10. Adaptador inicial de resultados — 2026-12-13

Foi criado `src/qmsi/validation/snapshot_adapter.py`, com a função `adapt_channel_observation`. Ela recebe:
- identificador do canal;
- resultado dataclass do calculador;
- sequência exata de eventos `SessionScopedTickEvent` consumida pelo cálculo;
- parâmetros e versão da feature;
- referência de evidência de completude para L.

O adaptador verifica identidade e cronologia dos eventos, correspondência do resultado com símbolo/contrato/fonte/sessão/calendário quando esses metadados existem no resultado, quantidade de eventos, limites inicial/final da janela, segmento e contagens de L. Os timestamps de recepção são obtidos dos eventos originais, não inferidos a partir do resultado agregado.

Para P, cuja estrutura `PriceFeatures` não carrega calendar_version nem segment_id, esses metadados são derivados dos eventos escopados. Para L, a contagem total do snapshot inclui negócios CONTINUOUS e eventos AUCTION fornecidos à função; somente segmentos CONTINUOUS são registrados como segmentos que contribuem para as features.

Testes sintéticos do adaptador estão em `tests/test_snapshot_adapter.py`. Eles testam a conversão de metadados e não substituem a execução integrada dos cinco calculadores com um mesmo feed real. O chamador ainda precisa fornecer exatamente a janela usada por cada cálculo; o adaptador não consegue provar isso independentemente.

**Próximo gate:** confirmar CI e executar um teste de integração que invoque os calculadores P/F/V/L/R em dados sintéticos controlados, gere as cinco observações pelo adaptador e construa um snapshot sincronizado.


## 11. Integração sintética dos cinco calculadores — 2026-12-13

Foi criado `tests/test_snapshot_integration.py`. O teste invoca os calculadores efetivos:
- `calculate_scoped_price_features` (P);
- `calculate_scoped_flow_features` (F);
- `calculate_scoped_volume_features` (V);
- `calculate_scoped_location_features` (L);
- `calculate_scoped_risk_features` (R).

Os resultados são convertidos pelo adaptador, reunidos em um snapshot e verificados quanto à identidade, janelas, contagens e disponibilidade temporal. O fixture contém dez eventos artificiais, com agressor classificado por uma etiqueta sintética e timestamps de recepção simulados.

**Não são cotações WIN, não são observações reais da B3 e não validam a completude de um feed.** O identificador de evidência de L no teste é explicitamente sintético.

A execução de CI para este novo teste está em andamento no momento desta atualização. A aprovação anterior da suíte, com 249 testes, corresponde ao commit `f6acec0` e antecede este teste de integração. O resultado da execução mais recente será registrado separadamente após confirmação.


## 12. Fechamento da validação estrutural — 2026-12-13

O modelo `ChannelSnapshot` agora também valida seus invariantes em `__post_init__`, impedindo que a construção direta ou uma cópia modificada por `dataclasses.replace` contorne as verificações de identidade, causalidade e base de disponibilidade feitas pelo construtor.

O teste `test_snapshot_model_rejects_identity_mutation_after_build` cobre essa proteção.

**CI confirmado:** execução 220, commit `d364b2e`, resultado `success`; **251 passed in 0.94s**. A execução abrange a implementação do adaptador, a integração sintética P/F/V/L/R e a validação do modelo de snapshot.

A aprovação cobre testes automatizados com fixtures sintéticas. Não cobre dados WIN reais, integridade de feed, disponibilidade operacional, calibração probabilística ou vantagem financeira.


## 13. Gate de integridade pré-cálculo — 2026-12-13

Foi criado `src/qmsi/validation/event_integrity.py` para auditar streams de eventos escopados antes do cálculo dos canais. O relatório registra:
- identidade de fonte, símbolo, contrato, sessão e calendário;
- ordem cronológica e ordenação de sequência em timestamps iguais;
- IDs de negócios duplicados e quantidade de IDs ausentes;
- eventos TRADE, CORRECTION e CANCEL;
- presença e cobertura de receive_timestamp;
- causalidade em relação a decision_timestamp;
- atribuição a sessão e segmento;
- política explícita para aceitar AUCTION ou exigir um único segmento CONTINUOUS.

Correções e cancelamentos são rejeitados como não reconciliados. A função não altera os eventos nem tenta adivinhar como aplicar a correção: isso exige uma política de reconciliação específica da fonte.

**Limite deliberado:** não sinalizamos lacunas numéricas de `sequence_number` como perda de negócios. Ainda não foi demonstrado que a sequência fornecida por uma fonte específica seja global, contínua e sem saltos legítimos. A ausência de lacunas só poderá ser avaliada depois de documentar essa semântica por fonte.

O validador não prova completude do feed. Ele detecta inconsistências observáveis nos eventos recebidos. Os testes em `tests/test_event_integrity.py` são sintéticos e verificam essas regras sem representar a semântica de um feed B3 real.


## 14. Encadeamento do gate de integridade ao adaptador

O adaptador agora executa `validate_scoped_tick_stream` antes de aceitar a observação:
- P/F/V/R exigem exatamente um segmento CONTINUOUS;
- L aceita segmentos CONTINUOUS e eventos AUCTION explicitamente classificados;
- IDs de negócios duplicados, correções/cancelamentos não reconciliados, identidade mista, timestamps regressivos e escopo de calendário inválido bloqueiam a adaptação.

A política continua sem exigir receive_timestamp por padrão: a ausência reduz a evidência para `EVENT_TIME_ONLY`, em vez de descartar automaticamente dados de pesquisa histórica. A decisão final sobre causalidade operacional é feita pelo construtor do snapshot.


## 15. CI após integração do gate de integridade — 2026-12-13

A primeira execução após ligar o gate ao adaptador encontrou uma falha exclusivamente no teste: faltava importar `dataclasses.replace` no arquivo de teste. A implementação do validador não foi apontada como causa. O import foi corrigido no commit `230abc1`.

**Execução 229:** GitHub Actions `success`; **264 passed in 0.93s**. A execução incluiu a integração P/F/V/L/R, o gate de integridade pré-cálculo, a rejeição de IDs duplicados no adaptador e as validações do modelo de snapshot.

A contagem representa testes automatizados, não amostras de mercado. Nenhum resultado empírico sobre WIN foi produzido.
