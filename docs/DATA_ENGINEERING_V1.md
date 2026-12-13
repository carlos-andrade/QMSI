# QMSI — DATA ENGINEERING V1

**Projeto:** Quantum Market State Indicator  
**Fase:** 1 — Data Engineering  
**Data:** 2026-12-11  
**Instrumento inicial:** WIN — Mini-Índice B3  
**Timezone de referência:** America/Sao_Paulo  
**Estado:** especificação técnica inicial; ingestão ligada a fornecedor ainda pendente.

## 1. Objetivo

Construir uma camada de dados independente de fornecedor e plataforma, que receba dados históricos ou intradiários, valide sua integridade, associe cada registro à sessão correta e produza um dataset canônico auditável.

Nenhum cálculo do motor matemático QMSI deverá consumir dados brutos diretamente.

## 2. Princípios obrigatórios

1. **Proveniência:** todo lote deve identificar fonte, instrumento, contrato, período, formato e método de aquisição.
2. **Tempo explícito:** timestamps devem ser timezone-aware. A referência de mercado é America/Sao_Paulo; armazenamento canônico deve preservar instante inequívoco.
3. **Sessão explícita:** a sessão não será inferida apenas pela data civil. Deve ser atribuída por calendário de negociação versionado.
4. **Sem mistura de sessões:** VWAP, TWAP, Cumulative Delta e demais acumuladores intradiários serão reiniciados em cada session_id.
5. **Sem fabricar fluxo:** OHLCV não equivale a negócios classificados por agressor. Delta estimado deverá ser identificado como estimativa.
6. **Sem correção silenciosa:** linhas inválidas serão rejeitadas ou colocadas em quarentena, com motivo registrado.
7. **Reprodutibilidade:** mesmo arquivo, configuração, versão de código e calendário devem produzir o mesmo resultado.
8. **Sem look-ahead:** nenhuma transformação operacional poderá consultar dados posteriores ao instante de cálculo.

## 3. Granularidade e escopo inicial

A granularidade primária aprovada para a V1 é negócio individual executado (tick/trade-by-trade). Barras OHLCV de 1 e 5 minutos poderão ser derivadas dos negócios para visualização, agregações e comparação com baselines; não substituem o dataset primário tick. Se uma fonte oferecer somente barras, esse material deverá ser tratado como dataset secundário, com escopo e aprovação próprios, e não poderá ser apresentado como cumprimento do gate de dados tick.

Instrumento inicial: contratos individuais WIN. Séries contínuas ajustadas não serão tratadas como contratos negociáveis. A regra de rolagem será documentada e não poderá ocultar descontinuidades.

## 4. Contrato canônico

Campos mínimos por barra:

| Campo | Tipo lógico | Obrigatório | Regra |
|---|---|---:|---|
| timestamp | datetime timezone-aware | Sim | Instante de referência da barra |
| symbol | string | Sim | Ex.: WIN |
| contract | string | Sim | Identificador do vencimento efetivamente negociado |
| session_id | string | Sim após calendar join | Identificador único do pregão/sessão |
| open | decimal/float | Sim | Preço válido |
| high | decimal/float | Sim | Maior ou igual a open, close e low |
| low | decimal/float | Sim | Menor ou igual a open, close e high |
| close | decimal/float | Sim | Preço válido |
| volume | integer | Sim | Volume não negativo; unidade documentada |
| financial_volume | decimal/float | Não | Unidade monetária e metodologia documentadas |
| buyer_aggressor_volume | integer/float | Não | Exige origem e regra de classificação |
| seller_aggressor_volume | integer/float | Não | Exige origem e regra de classificação |
| trade_count | integer | Não | Quantidade de negócios, se fornecida |
| source_id | string | Sim no lote | Identificador da fonte |

As unidades de volume e volume financeiro devem ser registradas por fornecedor. Não assumir que contratos, quantidade de negócios e volume financeiro são equivalentes.

## 5. Camadas de armazenamento

- **raw/**: cópia imutável do arquivo recebido.
- **quarantine/**: linhas ou lotes rejeitados, acompanhados de motivos.
- **processed/**: dados validados e normalizados.
- **manifests/**: proveniência, hashes, parâmetros, calendário e estatísticas do lote.

Não sobrescrever dados brutos. Correções devem gerar novo lote e novo manifesto.

## 6. Calendário de negociação

O calendário será uma tabela versionada com, no mínimo:

- session_id;
- session_date;
- market;
- timezone;
- open_timestamp;
- close_timestamp;
- session_type;
- source;
- calendar_version.

A sessão não será codificada como um horário fixo permanente no programa. Feriados, sessões especiais, alterações de horário e leilões exigem fonte e regra explícitas. A política para leilões e barras parciais será definida antes de incluí-los no dataset.

A atribuição de sessão deverá usar intervalos documentados. Registros fora de qualquer sessão válida serão rejeitados ou classificados como fora de sessão; nunca atribuídos automaticamente ao pregão anterior.

## 7. Regras de qualidade

### Bloqueantes
- timestamp ausente ou sem timezone;
- symbol ou contract ausente;
- OHLC não numérico ou não finito;
- high inferior a qualquer outro preço da barra;
- low superior a qualquer outro preço da barra;
- volume negativo;
- chave duplicada (timestamp, symbol, contract, interval);
- sessão inexistente ou incompatível com o calendário;
- timestamp fora da janela permitida.

### Alertas
- lacunas temporais;
- barras sem negócios;
- volume financeiro zero com volume positivo;
- saltos de preço extremos;
- mudança inesperada de unidade;
- desequilíbrio agressor inconsistente;
- divergência entre soma de barras e totais fornecidos pela origem.

Alertas não serão automaticamente corrigidos. A política de tolerância será calibrada com o fornecedor e documentada.

## 8. Acumuladores intradiários

Todo acumulador deverá ser indexado por session_id e contrato, no mínimo.

Exemplos:
- Cumulative Delta;
- volume acumulado;
- volume financeiro acumulado;
- numerador e denominador da VWAP;
- TWAP, caso venha a ser incluído.

Uma mudança de session_id implica reinicialização. Uma mudança de contrato também exige segregação, mesmo que ocorra dentro de uma data civil.

## 9. Manifesto de lote

Cada lote deverá registrar:
- batch_id;
- source_id e nome do fornecedor;
- instrumento e contrato;
- intervalo temporal;
- granularidade;
- timezone de origem;
- hash SHA-256 do arquivo bruto;
- tamanho e número de registros;
- número de registros aceitos/rejeitados;
- versão do schema;
- versão do calendário;
- versão do código;
- parâmetros de transformação;
- timestamp de ingestão;
- observações e limitações.

## 10. Estratégia de validação

A validação será incremental:
1. validação estrutural do arquivo;
2. validação de tipos e campos;
3. validação OHLCV;
4. detecção de duplicidades;
5. associação ao calendário;
6. verificação de lacunas;
7. reconciliação de totais com a fonte, quando disponível;
8. geração do manifesto.

Não haverá treinamento de modelos nem cálculo de sinais na FASE 1.

## 11. Critérios de aceite da FASE 1

- contrato canônico documentado;
- calendário externo versionado e associado por session_id;
- dados brutos preservados;
- validações bloqueantes automatizadas;
- quarentena com motivo;
- manifesto de proveniência reproduzível;
- acumuladores reiniciados por sessão e contrato;
- fornecedor e licença/termos de uso documentados;
- conjunto histórico piloto reconciliado.

## 12. Dependência pendente

A implementação do adaptador real depende da identificação da fonte dos dados intradiários WIN. Antes de escolher um fornecedor, verificar disponibilidade de:
- barras históricas de 1 minuto;
- negócios individuais;
- volume financeiro;
- classificação de agressor;
- histórico por contrato;
- política de correções e ajustes;
- licença de uso, armazenamento e processamento.

**Não presumir que COTAHIST atende ao requisito intradiário:** COTAHIST é um arquivo de histórico de negociações com granularidade e conteúdo próprios, não substitui automaticamente dados tick ou barras de 1 minuto para WIN.

## 13. Estado

Especificação V1 criada. O adaptador de fornecedor permanece bloqueado até decisão sobre a fonte de dados. Próximo entregável: piloto de ingestão com arquivo real e manifesto reproduzível.


## 14. Fonte histórica WIN — decisão de arquitetura (2026-12-12)

### 14.1 Decisão registrada

A fonte de referência do QMSI para dados do WIN será o acervo e a infraestrutura documental do repositório privado **[carlos-andrade/B3](https://github.com/carlos-andrade/B3)**.

- Repositório de origem: https://github.com/carlos-andrade/B3
- Branch de referência observada: `main`
- Repositório consumidor: https://github.com/carlos-andrade/QMSI
- Mercado inicial: futuro de Mini-Índice B3 (WIN)
- Estratégia nesta fase: utilizar arquivos históricos existentes no ecossistema B3; não iniciar uma nova aquisição automática de dados para o QMSI.
- O B3 é a fonte de organização, proveniência e localização dos dados. O QMSI mantém seu próprio contrato canônico, validações, manifests e datasets processados.

### 14.2 Evidência inspecionada

Na inspeção do README do repositório B3 em 2026-12-12, foram identificadas as seguintes estruturas e referências:

- `dados/market_data/`;
- `dados/cotahist/`;
- `scripts/ingestao/`;
- `governanca/`;
- documentação intitulada **Arquitetura dual — COTAHIST diário e negócios intradiários**;
- referência a rotinas e documentação de dados de pregão e negócio a negócio.

O README do B3 descreve o repositório como infraestrutura de pesquisa, ingestão, normalização, certificação e disponibilização de dados de mercado, com separação entre RAW, normalizado e certificado, além de regras de proveniência e validação.

**Limite da evidência:** a inspeção da raiz e do README confirma a existência dessas áreas e referências documentais, mas ainda não identifica um arquivo concreto de WIN, nem comprova sua granularidade, cobertura temporal, campos, licença, qualidade ou estado de certificação. Portanto, não declarar que o histórico intradiário WIN está pronto ou integralmente disponível sem inspecionar os artefatos específicos.

### 14.3 Separação de responsabilidades

1. **B3 — repositório de origem:** mantém os arquivos, pipelines, contratos, evidências e governança dos dados sob seu escopo.
2. **QMSI — repositório consumidor:** não altera nem duplica automaticamente o acervo B3. Implementa adaptadores de leitura controlada, validação independente contra o contrato QMSI e manifesto de cada lote efetivamente consumido.
3. **Dataset canônico QMSI:** só pode ser produzido depois da identificação do arquivo e da confirmação de seu formato, esquema, granularidade, timezone, instrumento/contrato e significado das unidades.

A integração inicial deve ser de leitura. Não criar workflows que modifiquem o B3, não mover arquivos entre repositórios e não estabelecer dependência automática entre pipelines sem decisão técnica versionada.

### 14.4 Regras específicas para o WIN

- Identificar explicitamente contratos e vencimentos WIN; não tratar uma série contínua ajustada como contrato negociável.
- Distinguir candles/barras, negócios individuais e dados agregados.
- Distinguir volume de contratos, quantidade de negócios e volume financeiro.
- Somente utilizar agressão compradora/vendedora quando a fonte documentar a classificação e sua metodologia.
- Não derivar Cumulative Delta real de OHLCV simples. Qualquer proxy deverá ser nomeada como estimativa e validada separadamente.
- Associar registros a calendário de pregão versionado e a `session_id` explícito.
- Reiniciar VWAP, TWAP, volume acumulado, Delta e demais acumuladores intradiários na abertura de cada sessão, sem transportar estado do pregão anterior.
- Preservar arquivo original e hash SHA-256; registrar caminho/referência, commit ou versão do B3 de onde o lote foi obtido.
- Registrar licença, termos de uso e permissões de armazenamento/processamento antes de redistribuir ou espelhar dados no QMSI.

### 14.5 Gate de entrada de dados

O adaptador WIN permanece **PENDENTE DE INSPEÇÃO DO ACERVO** até que se conclua, no mínimo:

1. inventário dos arquivos WIN em `dados/market_data/` e demais diretórios pertinentes do B3;
2. identificação de um arquivo piloto real e seu caminho no repositório;
3. leitura do layout e amostra de registros;
4. determinação de granularidade e cobertura temporal;
5. verificação de símbolo, vencimento, timestamp, timezone, OHLC, volume e demais campos disponíveis;
6. verificação de proveniência, certificação, licença e restrições;
7. mapeamento explícito para o contrato canônico QMSI;
8. testes com fixture baseada em amostra real e manifesto reproduzível.

Até o fechamento desses itens, não implementar um parser presumindo cabeçalhos, delimitadores, formato temporal ou semântica de campos.

### 14.6 Próxima atividade técnica

Inspecionar recursivamente o acervo B3, localizar os artefatos históricos relativos ao WIN e selecionar um arquivo piloto. Só então definir o adaptador de ingestão e seus testes.

**Estado da decisão:** fonte institucional escolhida (B3); arquivo histórico WIN específico e formato ainda não confirmados.


---

## 15. Aditivo de arquitetura — granularidade tick aprovada (2026-12-12)

Esta seção registra a decisão posterior da Especificação Técnica QMSI V1 e prevalece sobre qualquer referência anterior a barras de 1 minuto como granularidade primária.

### 15.1 Decisão

A granularidade primária da QMSI V1 é **negócio individual (tick / trade-by-trade)**. Neste documento, tick significa evento de negócio executado, não tick size do contrato.

Barras OHLCV poderão ser derivadas dos negócios para visualização, agregações e comparação com baselines. Não são a fonte observacional primária definida para a V1.

### 15.2 Contrato de evento pretendido

O contrato tick deverá ser definido após inspeção de uma amostra real e deverá contemplar, conforme efetiva disponibilidade da fonte:

- event_timestamp;
- symbol;
- contract;
- price;
- quantity e unidade;
- source_id;
- trade_id e/ou sequence_number, se fornecidos;
- aggressor_side e metodologia, se fornecidos;
- receive_timestamp, quando disponível;
- event_action para correções/cancelamentos, se existentes;
- referência ao payload bruto.

Não presumir que todos os campos opcionais existam. Não preencher agressor desconhecido com zero ou lado inferido. Não deduplicar negócios usando somente timestamp, preço e quantidade sem garantia de unicidade da fonte.

### 15.3 Estado do código atual

O contrato implementado em src/qmsi/data_contract.py e a suíte associada são orientados a barras OHLCV. Eles permanecem preservados como implementação existente, mas **não constituem implementação do contrato tick**.

A evolução deverá criar contrato e validação próprios para eventos de negócio, com testes unitários e de integração baseados em amostra real. Não adaptar silenciosamente a semântica de barras para ticks.

### 15.4 Dependência da atualização B3

A base do repositório B3 está em atualização. Por decisão do responsável, o QMSI não deverá, nesta etapa, inventariar para ingestão, copiar, baixar, transformar ou integrar arquivos WIN do B3. A escolha do B3 como fonte de referência permanece registrada; a inspeção do acervo e a seleção do arquivo piloto serão retomadas somente após conclusão da atualização e autorização.

### 15.5 Prevalência documental

Em caso de divergência:
1. QMSI_ESPECIFICACAO_TECNICA_V1.md define as decisões de produto, matemática e granularidade;
2. este documento define a engenharia de dados, respeitando a decisão tick;
3. código existente descreve somente o que está efetivamente implementado e testado.

A decisão tick não declara concluída a FASE 1. Permanecem pendentes o arquivo real, layout, proveniência, direitos de uso, contrato tick, calendário aplicável, testes e manifesto de um lote piloto.


---

## 16. Aditivo — auditoria B3 e contrato canônico tick (2026-12-12)

### 16.1 Resultado da auditoria

A auditoria direta do repositório B3 está documentada em docs/B3_SOURCE_AUDIT_QMSI_2026-12-12.md.

Resultado: o acervo B3 auditado contém amostras BDI diárias por vencimento, mas não foi identificada uma fonte gratuita e autorizada de negócios individuais WIN. A amostra de 25/11/2026 possui uma observação diária para WINZ26, e o manifesto a classifica como amostra derivada do texto indexado do PDF, ainda não totalmente reconciliada. As amostras de 2020–2022 examinadas são agregadas; amostras detalhadas por vencimento foram confirmadas a partir de 15/12/2023.

BDI, BVBG.086.01 e BVBG.187.01, conforme as amostras/documentação consultadas, não fornecem sequência trade-by-trade, timestamp por execução e agressor por negócio. Não usar esses arquivos como tick data.

### 16.2 Política e bloqueios

A aquisição atual mantém custo zero e origem B3 exclusiva, conforme a documentação vigente do dossiê WIN. UP2DATA contratado, Nelogica Data Solution, UMDF e distribuidores pagos estão excluídos. A documentação sobre Nelogica como fonte tick é apenas descoberta técnica e não altera essa política.

Pesquisa por Pregão e BDI PDF/Acervo não podem ser automatizados sob os avisos atuais. BDI Table API e COTAHIST Daily permanecem REVIEW_REQUIRED. A Issue #97 está aberta. A automação de descoberta WINFUT não é um coletor de dados.

### 16.3 Contrato canônico implementado

Foi criado src/qmsi/tick_contract.py, independente de fornecedor e sem adapter B3. O modelo TickEvent valida:
- event_timestamp e receive_timestamp timezone-aware, normalizados para UTC;
- preço e quantidade como Decimal finito e positivo;
- símbolo, contrato e source_id não vazios;
- sequence_number inteiro não negativo quando fornecido;
- agressor UNKNOWN por padrão;
- agressor BUY/SELL exige aggressor_method;
- CORRECTION/CANCEL exige referência ao negócio original.

O modelo não atribui session_id no evento bruto. A função assign_tick_sessions em src/qmsi/session.py associa event_timestamp a calendários versionados usando intervalos [open, close), preservando eventos fora da sessão como não atribuídos. A deduplicação não é executada pelo contrato genérico, pois depende das garantias de identidade e sequência da fonte real.

### 16.4 Testes e limites

Foi criado tests/test_tick_contract.py com testes sintéticos. Uma execução local isolada dos 13 testes do contrato tick, 1 teste de sessão tick e 7 testes existentes reproduzidos a partir do snapshot consultado resultou em 21 passed. Não foi execução de CI/GitHub Actions nem prova de compatibilidade com um fornecedor real.

Permanecem pendentes: adapter B3, parser, ingestão real, manifesto de lote tick, integração com calendário, testes de integração com arquivo real e validação empírica.

**Regra:** contrato canônico criado não significa fonte tick disponível; testes sintéticos aprovados não significam dados de mercado validados.

## 17. Gate de adaptador de fonte — contrato V1 (2026-12-13)

O contrato normativo de adaptadores foi separado em `docs/SOURCE_ADAPTER_CONTRACT_V1.md`. Ele define evidências, perfil semântico, mapeamento para `TickEvent`, identidade, ordenação, reconciliação de correções/cancelamentos, pipeline e testes mínimos.

### 17.1 Resolução do estado da fonte WIN

A auditoria `docs/B3_SOURCE_AUDIT_QMSI_2026-12-12.md` concluiu que o acervo B3 examinado não fornece uma fonte gratuita e autorizada de negócios individuais WIN. Assim, a indicação anterior da seção 14.6 para inspecionar o acervo como próximo passo de ingestão fica condicionada à existência de nova evidência documental ou autorização. Não há arquivo piloto tick elegível identificado no estado auditado.

### 17.2 Decisão operacional

- O contrato canônico e os módulos de validação continuam independentes de fornecedor.
- Nenhum parser/adaptador WIN será implementado com base em layout presumido.
- Não iniciar aquisição automática, não contornar avisos de uso e não converter BDI/EOD em eventos tick.
- Correções e cancelamentos permanecem bloqueantes até existir semântica de origem e política de reconciliação demonstradas.
- Uma fonte futura deverá passar integralmente pelo gate de `SOURCE_ADAPTER_CONTRACT_V1.md`, incluindo direitos, fixture real autorizada, manifesto e testes.

**Estado:** especificação do adaptador concluída; integração de fonte WIN bloqueada por ausência de fonte tick gratuita/autorizada comprovada. A FASE 1 não está concluída.

## 18. Replay determinístico point-in-time — implementação inicial (2026-12-13)

Foi implementado `src/qmsi/validation/replay.py`, com a API `replay_at_decisions` e os tipos `ReplayClock` e `ReplayFrame`.

A implementação distingue:
- `EVENT_TIME`: disponibilidade por event_timestamp; timestamps iguais exigem sequence_number estritamente crescente.
- `RECEIVE_TIME`: disponibilidade por receive_timestamp; exige timestamp de recepção em todos os eventos e preserva a ordem de captura em empates.

As decisões são UTC e não decrescentes. A fronteira de disponibilidade é inclusiva. Cada frame transporta somente eventos recém-disponíveis e uma contagem cumulativa, evitando replicar o histórico integral em cada decisão. Chegadas cujo event_timestamp regrede no replay RECEIVE_TIME são contabilizadas como tardias.

O replay bloqueia mistura de source_id/symbol/contract e CORRECTION/CANCEL não reconciliados. Não deduplica trade_id, não interpreta gaps de sequência, não atribui sessão, não comprova completude e não ordena silenciosamente os eventos. A entrada deve estar previamente ordenada pela base temporal escolhida.

A especificação e as limitações estão em `docs/DETERMINISTIC_REPLAY_V1.md`. A suíte `tests/test_replay.py` utiliza exclusivamente dados sintéticos; não há feed WIN real nem validação operacional. A chamada atual valida todo o lote antes de emitir os frames e ainda não é um consumidor streaming de produção.

**Estado:** replay point-in-time inicial implementado; integração com calendário, snapshots e fixture real autorizada permanece pendente.

### 18.1 Proteção de metadados temporais

O frame expõe `represents_operational_availability`: True somente em RECEIVE_TIME. Em EVENT_TIME, `max_receive_timestamp_seen` não expõe timestamps de recepção posteriores à decisão. O payload canônico original permanece imutável; por isso, consumidores de EVENT_TIME não podem consultar `receive_timestamp` do evento como feature disponível na decisão. Para backtests operacionais, usar RECEIVE_TIME e exigir timestamps de recepção confiáveis.

### 18.2 Verificação automatizada

A GitHub Actions run 246 (`49130451816`), associada ao commit de testes `3bc8afe`, concluiu com sucesso: 278 testes aprovados em 1,04 s. A execução inclui a suíte do replay e os testes existentes. O resultado não é validação com dados reais.
