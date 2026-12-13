# QMSI — Roadmap de Engenharia V1

**Mercado inicial:** WIN / Mini-Índice B3  
**Plataforma:** Python  
**Princípio:** matemática correta, implementação verificável, validação independente e vantagem estatística demonstrada.  
**Estado deste roadmap:** 2026-12-13

## 1. Situação atual

A FASE 1 — Data Engineering está parcialmente implementada. O QMSI contém contratos canônicos de eventos, calendário segmentado, Schedule Registry bitemporal, replay RECEIVE_TIME, resolução point-in-time, snapshots P/F/V/L/R, integridade pré-cálculo e agregação por contagem de negócios. A aquisição, preservação e reconciliação histórica dos dados WIN são responsabilidade do repositório B3; o QMSI consome releases versionados por meio de um contrato de integração.

O perfil visual operacional confirmado pela captura é WINZ26 60000T. O agregador genérico foi implementado com 60.000 como parâmetro de referência. A CI do commit que introduziu seus testes aprovou 319 testes em 0,79 s (run 320, ID 49138855981). A aprovação cobre fixtures sintéticas; não prova equivalência com Profit nem validação com feed real.

A disponibilidade e o estado dos dados WIN devem ser acompanhados no repositório B3. No QMSI, a integração com releases reais e a validação empírica do modelo permanecem pendentes; nenhuma vantagem estatística foi demonstrada.

## 2. Roadmap por fases e gates

### FASE 0 — Governança e especificação
**Estado: substancialmente concluída; manutenção contínua.**

Entregas:
- escopo QMSI, princípios, hipóteses H1–H7 e critérios de validação;
- contrato de evento tick e proveniência;
- arquitetura modular e regras anti-leakage;
- decisões registradas e documentação versionada.

Gate de saída:
- definições e interfaces revisadas;
- nenhuma hipótese apresentada como resultado empírico.

### FASE 1 — Data Engineering e cronologia point-in-time
**Estado: parcialmente concluída; fase atual.**

Implementado:
- TickEvent canônico;
- calendário segmentado e atribuição de sessão;
- Schedule Registry bitemporal para grades FUT WIN cadastradas;
- replay determinístico RECEIVE_TIME;
- resolução bitemporal por valid time e knowledge time;
- Snapshot Orchestrator P/F/V/L/R;
- gate de integridade pré-cálculo;
- Trade-count Bar Builder, com 60.000 eventos por barra como referência operacional.

Trabalho restante, em ordem:
1. Calendar Artifact Registry bitemporal: **registry implementado e integrado ao resolvedor point-in-time**; persiste artifact_id e SHA-256 no snapshot quando usado. Falta cadastrar e auditar artefatos oficiais completos. Não sobrescrever calendar_version já consumido.
2. Identidade bitemporal de contratos futuros: **schema/registry implementado e testado**; a página oficial B3 de vencimentos foi transcrita para 2026–2027, mas o cadastro ainda não pode ser materializado: a semântica UDN/LF já foi confirmada pela B3 (UDN = último dia de negociação; LF = liquidação financeira) e registrada em `docs/B3_WIN_CONTRACT_EXPIRY_EVIDENCE_2026_2027.md`; a primeira data de negociação/listagem por contrato ainda não foi comprovada. Falta integrar a identidade como gate obrigatório do replay.
3. Auditoria de cobertura do calendário: sessões, feriados, horários especiais, leilões, pausas, segmentos e mudanças históricas. Registrar lacunas; não inferir horários.
4. Identidade de instrumento/contrato WIN: distinguir símbolo contínuo, contrato negociável, vencimento, datas de negociação, vencimento final e política de rolagem; proibir mistura de contratos nos cálculos que exigem identidade única. A política de rolagem permanece decisão separada e ainda não definida.
5. Reconciliação de eventos: especificar semântica da fonte para trade_id, sequence_number, duplicidade, correção, cancelamento, timestamp e receive_timestamp; só então liberar ações CORRECTION/CANCEL.
6. Integração com o repositório B3: definir e validar o contrato de consumo dos releases WIN publicados por B3, preservando versão, checksum, proveniência, semântica dos eventos e limitações. Não duplicar aquisição, scraping, parsing ou reconstrução histórica no QMSI.
7. Testes de carga e replay: volume realista, memória, latência, reprodutibilidade e comportamento em chegadas tardias.
8. Reconstrução 60K: comparar OHLC, contagem, fronteiras e barras parciais contra exportação comparável do Profit. A equivalência permanece não comprovada até essa reconciliação.

Gate de saída:
- calendário e contrato selecionados point-in-time;
- fonte autorizada e semanticamente reconciliada;
- eventos sem ambiguidades críticas ou explicitamente em quarentena;
- replay reproduzível;
- comparação 60K documentada, sem alegar equivalência não demonstrada.

### FASE 2 — Auditoria empírica dos canais P/F/V/L/R
**Estado: contratos e auditoria estrutural implementados; validação empírica pendente.**

Entregas:
- especificar entradas, janelas, normalização, missingness e limitações de cada canal;
- medir dependência e redundância em dados reais;
- testar estabilidade por sessão, contrato e regime;
- avaliar cobertura e qualidade do agressor;
- verificar completude exigida pelo canal L.

Gate de saída:
- dataset auditado e rastreável;
- contribuição incremental e redundância medidas;
- nenhum canal tratado como independente sem evidência.

### FASE 3 — Núcleo matemático quantum-inspired
**Estado: fundamentos e primitivas iniciais existentes; integração empírica pendente.**

Trabalho:
1. Formalizar espaço de estados, base, amplitudes complexas, fase e normalização.
2. Definir transformação reproduzível de features dos canais em amplitudes.
3. Avaliar dimensão 2 versus espaço multidimensional.
4. Implementar e testar matriz de densidade, hermiticidade, positividade, traço unitário, pureza e coerência.
5. Definir observáveis e interpretação de interferência.
6. Separar amplitudes, scores, estados latentes e probabilidades futuras calibradas.
7. Comparar com combinações clássicas usando exatamente as mesmas entradas.

Gate de saída:
- invariantes matemáticos aprovados;
- mapeamento de features justificado e versionado;
- hipóteses H1–H5 operacionalizadas;
- nenhum significado físico atribuído ao mercado por analogia quântica.

### FASE 4 — Estados e previsão probabilística
**Estado: especificação e validação pendentes.**

Estados-alvo:
- continuidade;
- desaceleração;
- absorção;
- exaustão;
- transição;
- reversão.

Trabalho:
- definir rótulos, horizonte, critérios de confirmação e invalidação;
- distinguir transição de reversão;
- estabelecer política para eventos ambíguos e classes raras;
- produzir probabilidades condicionais calibradas;
- testar Brier Score, Log Loss, ECE, precisão, recall e matriz de confusão.

Gate de saída:
- protocolo de rotulagem anterior ao teste;
- calibração OOS;
- comparação com baselines simples;
- incerteza e horizonte reportados.

### FASE 5 — Validação temporal e financeira
**Estado: pendente.**

Protocolo:
- divisão cronológica e walk-forward;
- treino/validação/teste estritamente separados;
- purging/embargo quando houver sobreposição de labels;
- normalizadores ajustados somente no treino;
- ablação por canal e por componente matemático;
- robustez por regime, contrato e período;
- controle de múltiplas tentativas e seleção retrospectiva;
- custos, slippage, liquidez e regras de execução realistas.

Métricas:
- estatísticas: Brier, Log Loss, ECE, precisão, recall;
- financeiras: expectativa líquida, Profit Factor, drawdown, Sharpe, Sortino, ganho/perda, giro e custos.

Gate de saída:
- resultado fora da amostra;
- robustez e incerteza documentadas;
- vantagem incremental contra baselines demonstrada ou hipótese rejeitada.

### FASE 6 — Integração e execução assistida
**Estado: não iniciada.**

Somente após aprovação das fases anteriores:
- API estável de inferência;
- observabilidade e logs de decisão;
- integração opcional com Profit/NTSL como camada de apresentação/execução;
- limites de risco, kill switch, reconciliação de ordens e monitoramento;
- piloto controlado antes de qualquer operação real.

Gate de saída:
- operação em paper/simulação validada;
- comportamento de falha testado;
- nenhuma execução automática baseada apenas em score não calibrado.

## 3. Dependências críticas

A sequência de dependência é:

`Calendar Artifact Registry → identidade/rolagem WIN → reconciliação e fonte tick → replay confiável → auditoria empírica dos canais → núcleo quantum-inspired → estados/probabilidades → validação OOS → integração`

O construtor 60K é uma projeção derivada paralela do fluxo de eventos; não substitui a fonte tick nem bloqueia a investigação de propriedades que não dependam da equivalência visual com o Profit.

## 4. Critérios de parada

O projeto deve simplificar ou interromper componentes quando:
- não houver fonte com direitos e granularidade suficientes;
- a cronologia operacional não puder ser demonstrada;
- um canal não tiver qualidade ou contribuição incremental;
- interferência/coerência/entropia não superarem baselines clássicos;
- probabilidades não forem calibráveis ou não generalizarem;
- custos eliminarem a expectativa líquida.

Resultados negativos são resultados válidos. Não será declarada vantagem sem evidência OOS independente.

## 5. Próxima entrega de engenharia

As próximas entregas do QMSI são: (a) formalizar o contrato de integração com releases versionados do repositório B3; (b) consolidar a transformação causal P/F/V/L/R → amplitudes complexas, incluindo política de missingness e normalização; (c) implementar um baseline clássico com as mesmas entradas; (d) definir e testar a representação de fase/interferência sem arbitrariedade; (e) formalizar rótulos e horizontes dos estados de mercado. A FASE 1 do QMSI será concluída quando a integração, a cronologia point-in-time e os gates internos forem demonstrados. A aquisição e a reconciliação da série histórica permanecem sob responsabilidade do repositório B3.
