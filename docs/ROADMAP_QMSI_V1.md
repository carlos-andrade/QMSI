# QMSI — Roadmap de Engenharia V1

**Mercado inicial:** WIN / Mini-Índice B3  
**Plataforma:** Python  
**Finalidade:** Combined — análise de estados e investigação preditiva  
**Atualização:** 2026-12-14

## Situação atual

O QMSI possui primitivas matemáticas C², matriz de densidade, pureza e entropias; extratores/contratos P/F/V/L/R; snapshots causais com proveniência e missingness; replay e resolução temporal/bitemporal; integridade de eventos; infraestrutura de calendário/contrato; e construtor de barras por contagem de negócios (60.000 como referência, sem equivalência Profit comprovada).

Foi implementado o primeiro **Feature Registry + Feature Transformer V1**: catálogo versionado de features com canal, unidade e janela; normalização robusta por mediana/IQR ajustada somente no treino; máscara explícita de ausência; rejeição de valores não numéricos, infinitos, amostras insuficientes e IQR zero. Testes unitários foram adicionados. A CI do Transformer (workflow 49154822991) concluiu com sucesso. A execução posterior do catálogo (workflow 49157318742) revelou dois testes com expectativa de IQR incompatível com a interpolação padrão do pandas e uma asserção que não isolava a duplicidade de coluna; os testes foram corrigidos no commit fe7533c e a CI subsequente (workflow 49160081998) concluiu com sucesso. Nenhuma vantagem preditiva ou financeira foi demonstrada. O catálogo candidato P/F/V/L/R foi adicionado com nomes alinhados ao achatamento real dos snapshots e janelas distintas preservadas. Foi implementada auditoria descritiva de qualidade por feature (cobertura, missingness, cardinalidade e estatísticas robustas), sem limiares automáticos ou seleção implícita. A CI da auditoria de qualidade e das correções anteriores concluiu com sucesso (workflow 49160081998). A camada registry-aware de dependência foi implementada, documentada e testada; sua CI concluiu com sucesso (workflow 49161226477). Foi adicionada uma auditoria de comparabilidade temporal por par de canais, que compara tipo, contagem, limites, parâmetros e relação entre intervalos de timestamps. A auditoria declara explicitamente que igualdade de limites não prova igualdade do conjunto de eventos; a primeira CI da auditoria temporal (workflow 49161550527) encontrou três falhas nos fixtures: observações L exigem referência de atestação de completude. O fixture foi corrigido no commit 1485412, cuja CI (workflow 49161642951) concluiu com sucesso. A evolução seguinte adicionou fingerprint SHA-256 da sequência ordenada de IDs homogêneos por janela. Comparação exata só é habilitada para TRADE_ID e RAW_PAYLOAD_REFERENCE; sequência numérica permanece não verificável até documentar escopo e unicidade na fonte. A CI do fingerprint (workflow 49162467137) concluiu com sucesso. Testes adicionais cobrem a geração do fingerprint por TRADE_ID, o status não verificado de sequência e a ausência de fingerprint quando não há identificadores; a CI desses testes (workflow 49162560768) concluiu com sucesso. Os resultados estruturais não equivalem a validação empírica. Foi adicionada uma primitiva isolada de ledger bitemporal para revisões de negócios: substituição integral e cancelamento passam a valer apenas a partir do respectivo knowledge_time; referências órfãs, IDs duplicados, revisões concorrentes e revisões após cancelamento falham de forma fechada. A implementação tem testes sintéticos e documentação própria. A primeira CI do ledger (workflow 49162864734) falhou em 1 teste porque a asserção esperava a rejeição de identidade na resolução, enquanto o contrato rejeita a revisão já no construtor; a asserção foi corrigida. A revisão também identificou risco de antecipação de originais ainda não recebidos e de substituições com timestamp futuro. O ledger agora omite originais ainda não recebidos, rejeita negócios recebidos com timestamp futuro e exige igualdade entre receive_timestamp da substituição e knowledge_time. Foram adicionados testes sintéticos de regressão. A CI do código corrigido (workflow 49163559728) concluiu com sucesso: 378 testes passaram em 1,28 s. A aprovação cobre a implementação e os testes sintéticos, não a compatibilidade com dados reais B3. O ledger não está integrado ao replay/snapshot e não deve receber dados B3 até que o contrato da fonte confirme a semântica de correção e o timestamp de conhecimento.

## Fronteira B3/QMSI

O repositório **B3** adquire, preserva, faz parsing, reconcilia, licencia, audita e publica datasets versionados. O **QMSI** consome releases publicados e é responsável pelo adaptador, modelo, canais, estados, previsão e validação. Não duplicar aquisição histórica no QMSI. O adaptador definitivo depende da inspeção do contrato real de publicação B3.

## Roadmap e gates

| Fase | Entrega | Estado |
|---|---|---|
| 0 | Governança, especificação, hipóteses e arquitetura | Substancialmente concluída |
| 1 | Adaptador de releases B3, cronologia e matriz causal | Ledger, replay reconciliado, ponte de sessão e construtor de snapshots implementados em camadas; CI sintética da ponte aprovada; release real e adaptador B3 pendentes |
| 2 | Auditoria empírica P/F/V/L/R, cobertura, dependência e contribuição incremental | Auditorias estruturais e fingerprint de membership implementados; contrato da fonte e dados reais pendentes |
| 3 | Feature Registry, normalização, missingness e baseline clássico | Registry/Transformer, catálogo, auditoria de qualidade, dependência registry-aware e auditoria temporal implementados; baseline pendente |
| 4 | Dimensão do espaço, amplitudes, fase, interferência, coerência e observáveis | Pesquisa/especificação pendente |
| 5 | Rótulos de estados e previsão probabilística calibrada | Protocolo temporal e extrator de janelas implementados; envelope imutável de configuração experimental adicionado; CI da nova configuração pendente; métricas operacionais dos seis estados e classificador ainda pendentes |
| 6 | Walk-forward, OOS, ablação, robustez e validação financeira | Pendente |
| 7 | API/runtime, observabilidade e integração opcional Profit/NTSL | Não iniciada |

### FASE 1 — Interface de dados e matriz causal
Inspecionar manifesto e contrato efetivamente publicados por B3; adaptar sem adquirir dados; validar identidade, timestamps, sequência, correções/cancelamentos, proveniência e checksum; preservar janelas e disponibilidade; não preencher ausências com zero.

**Gate:** release rastreável, contrato real validado e cronologia sem ambiguidade crítica.

### FASE 2 — Auditoria dos canais
Medir cobertura, missingness, dependência, redundância e contribuição incremental; considerar janelas TRADE_COUNT, CLOCK_TIME e SESSION_CUMULATIVE; avaliar classificação agressora e completude de L.

**Gate:** relatório empírico rastreável; independência não presumida.

### FASE 3 — Features e baseline
Catálogo candidato de 27 features implementado e alinhado às saídas atuais; transformer ajustado apenas no treino de cada fold; auditoria descritiva reporta cobertura, missingness, cardinalidade e quartis sem decidir automaticamente a inclusão. Próximo: executar qualidade e dependência em releases reais e estudar estabilidade por sessão/regime; correlação é apenas descritiva. O baseline clássico depende de rótulos e horizonte formalizados; não inventar targets para antecipar essa etapa.

**Gate:** pipeline causal reproduzível e baseline mensurável.

### FASE 4 — Núcleo quantum-inspired
Avaliar C² versus dimensão maior; cinco canais não cabem sem compressão justificada. Definir mapeamento de amplitudes versionado e determinístico. Não introduzir fase manual; exigir variável observável e causal. Testar matriz de densidade, pureza, coerência, entropia e interferência contra baseline.

**Gate:** invariantes matemáticos e contribuição incremental demonstrados.

### FASE 5 — Estados e probabilidades
O protocolo candidato está documentado em [STATE_LABELING_PROTOCOL_V1.md](STATE_LABELING_PROTOCOL_V1.md). O extrator de janelas futuras está implementado em [label_windows.py](../src/qmsi/validation/label_windows.py), com contrato em [FUTURE_LABEL_WINDOW_BUILDER_V1.md](FUTURE_LABEL_WINDOW_BUILDER_V1.md) e testes sintéticos em [test_label_windows.py](../tests/test_label_windows.py). Ele separa horizontes CLOCK_TIME e TRADE_COUNT, exclui o instante t, exige atestação externa de cobertura para horizonte de relógio e censura a janela ao cruzar sessão. CI confirmada com sucesso no commit `f2177c442b895f8d52f7f6f3c99b154306a1e288`: 404 testes aprovados em 1,40 s (workflow 49170482479). O módulo não classifica os seis estados nem fixa limiares. Foi adicionado [EXPERIMENT_CONFIGURATION_V1.md](EXPERIMENT_CONFIGURATION_V1.md), com `ExperimentConfig` e `ExperimentParameter` imutáveis, vínculo a versões/hash do dataset, horizonte, métodos causais, base de preço, política de revisão/sessão, parâmetros unitários e fingerprint SHA-256. A configuração registra um desenho; não valida seus parâmetros nem classifica estados. Testes sintéticos em `tests/test_experiment_config.py`; CI confirmada com sucesso no workflow 49175337536. Foi especificado [MULTILABEL_STATE_OBSERVABLES_V1.md](MULTILABEL_STATE_OBSERVABLES_V1.md), definindo observáveis, condições de disponibilidade e critérios configuráveis para os seis estados, preservando sobreposição multi-label e sem impor thresholds universais. Foi registrada a revisão independente [INTERFERENCE_FALSIFICATION_REVIEW_V1.md](INTERFERENCE_FALSIFICATION_REVIEW_V1.md): a fórmula de interferência testada falhou nos dois cenários sintéticos e não deve ser promovida; a revisão identifica baseline de prevalência ausente, clipping não auditado, calibração por fold e semântica de purging como próximos controles. Foi implementado o contrato de decisão multi-label em `state_label_contract.py`, com os seis estados independentes, evidência por critério, status TRUE/FALSE/UNAVAILABLE/AMBIGUOUS e proveniência por hash de dataset/configuração. A agregação não cria precedência entre estados; um critério requerido explicitamente não satisfeito torna aquele estado FALSE, evidência ambígua torna-o AMBIGUOUS e ausência não resolvida torna-o UNAVAILABLE. Foram adicionados testes sintéticos e exportação pública do contrato; a execução da CI para estes commits ainda não foi localizada/confirmada. Próximos passos: fechar CI, adicionar testes de integração com janelas futuras e evidência P/F/V/L/R, e auditar o protocolo de falsificação com baseline de prevalência e diagnósticos por fold.

**Gate:** rótulos predefinidos e reproduzíveis, testes de cronologia/leakage aprovados, calibração OOS e comparação com baseline.

### FASE 6 — Validação
Walk-forward cronológico, purging/embargo quando aplicável, ablação, robustez por regime/contrato/período, controle de múltiplas tentativas, custos e slippage. Métricas: Brier, Log Loss, ECE, precisão, recall, matriz de confusão; expectativa líquida, PF, drawdown, Sharpe, Sortino, giro e custos.

**Gate:** ganho incremental OOS demonstrado ou hipótese rejeitada.

### FASE 7 — Runtime
Somente após validação: API, logs, observabilidade, integração opcional Profit/NTSL, limites de risco, kill switch e piloto em simulação.

## Hipóteses H1–H7

H1 interferência agrega informação; H2 coerência relaciona-se a persistência/instabilidade; H3 divergência entre canais detecta mudança; H4 fluxo/volume/deslocamento identificam absorção; H5 entropia agrega informação; H6 previsão supera baselines; H7 generaliza fora da amostra. Cada hipótese exige nula, variáveis, horizonte, baseline, métrica e critério definidos antes do teste.

## Critérios de parada

Se o método quantum-inspired não superar baselines clássicos sob comparação justa, simplificar ou remover a complexidade. Fixtures sintéticas não substituem dados reais. Não declarar vantagem sem validação independente fora da amostra.

**Próxima entrega QMSI:** executar e corrigir a CI do contrato multi-label; integrar a avaliação dos critérios com `FutureLabelWindow` e observáveis causais P/F/V/L/R; testar censura, sobreposição, ausência de fluxo, revisões e leakage. Em paralelo, evoluir o teste de falsificação para incluir baseline de prevalência, estabilidade de theta, clipping/domain diagnostics e calibração por fold. A integração com releases reais permanece condicionada ao contrato publicado pelo repositório B3; QMSI não duplica aquisição.

## Visualização conceitual do QMSI V1

Foram adicionadas duas pranchas vetoriais ao repositório para orientar a futura interface gráfica. São mockups de arquitetura e apresentação, não telas de um sistema operacional já implementado.

### 1. Estado de mercado no gráfico

![QMSI V1 — visualização conceitual do gráfico](images/QMSI_V1_GRAFICO_ESTADO.svg)

A proposta separa o gráfico de preço do painel de observações P/F/V/L/R. Os canais exibem features observadas e suas janelas; não exibem probabilidades ou sinais de compra/venda ainda não definidos e calibrados.

### 2. Reconciliação temporal e pipeline

![QMSI V1 — replay reconciliado e snapshots](images/QMSI_V1_REPLAY_SNAPSHOTS.svg)

A proposta mostra a sequência ledger bitemporal → replay reconciliado → sessão/calendário → snapshots P/F/V/L/R. Correções e cancelamentos são representados como eventos conhecidos apenas a partir do respectivo instante de recepção.

**Natureza das imagens:** diagramas sintéticos de referência visual. Não usam cotações reais da B3, não afirmam equivalência com o Profit e não demonstram vantagem preditiva. A esfera/amplitudes quantum-inspired permanece fora da visualização operacional até que a definição matemática e a validação sejam aprovadas.
