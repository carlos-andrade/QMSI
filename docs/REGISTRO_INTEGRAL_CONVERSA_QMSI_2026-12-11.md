# REGISTRO INTEGRAL DA CONVERSA — QMSI

**Projeto:** Quantum Market State Indicator (QMSI)  
**Repositório:** https://github.com/carlos-andrade/QMSI  
**Data:** 2026-12-11  
**Mercado inicial:** WIN — Mini-Índice B3  
**Plataforma:** Python  
**Escopo:** consolidação da conversa de concepção e especificação QMSI V1  
**Estado:** especificação estruturada; implementação e validação empírica pendentes.

---

## 1. Objetivo deste documento

Este documento reúne em um único arquivo o conteúdo técnico relevante da conversa sobre a utilização de formalismos matemáticos inspirados na mecânica quântica para construir um indicador de mercado financeiro.

O registro inclui a pergunta inicial, a proposta conceitual, as decisões tomadas, a especificação matemática, a arquitetura, as hipóteses científicas, o plano de validação e os próximos passos.

É um registro de pesquisa. Não representa prova de eficácia, recomendação de investimento ou sistema já implementado.

# PARTE I — ORIGEM DA IDEIA

## 2. Pergunta inicial: superposição de estados

Foi apresentada a representação de um qubit:

\[
|\psi\rangle=\alpha|0\rangle+\beta|1\rangle
\]

Onde:
- α representa a amplitude associada ao estado 0;
- β representa a amplitude associada ao estado 1.

Com a condição de normalização:

\[
|\alpha|^2+|\beta|^2=1
\]

Ao medir o qubit, obtém-se um resultado clássico: 0 ou 1.

Também foi destacada a ressalva de que superposição não significa que o computador esteja simplesmente executando duas operações clássicas simultaneamente. O processamento quântico depende também de interferência e emaranhamento.

A pergunta de pesquisa foi: **é possível criar um indicador de mercado financeiro utilizando esses conceitos?**

## 3. Resposta conceitual

Sim, é possível desenvolver um indicador financeiro inspirado na matemática da mecânica quântica sem precisar de um computador quântico.

A proposta é implementar o formalismo matemático em um computador convencional, utilizando Python inicialmente.

A distinção científica é obrigatória:

**O QMSI será um modelo clássico quantum-inspired. Não será um computador quântico, não executará estados físicos quânticos e não utilizará emaranhamento físico.**

O interesse está em investigar se amplitudes complexas, fases, interferência, coerência e representações probabilísticas oferecem uma forma útil de combinar informações de mercado.

A hipótese de trabalho é que o mercado pode apresentar simultaneamente evidências de pressão compradora, pressão vendedora, absorção, desequilíbrio de fluxo, expansão de volatilidade e incerteza direcional. Em vez de reduzir imediatamente essas evidências a um único sinal, o modelo procurará representar a relação entre elas.

# PARTE II — PROPOSTA CONCEITUAL QMSI

## 4. Nome, finalidade e escopo

**QMSI — Quantum Market State Indicator**

Finalidade escolhida: **combined**, abrangendo:
1. identificação de regimes de mercado e transições;
2. detecção de exaustão, absorção e possíveis reversões;
3. estimação de probabilidades de continuação, reversão e neutralidade.

Decisões do usuário:
- Mercado inicial: WIN — Mini-Índice da B3.
- Plataforma: Python.
- Finalidade: combined.
- Estratégia: motor matemático independente da plataforma de negociação; integração com Profit/NTSL somente após validação.

## 5. Representação direcional

Adota-se:

\[
|\psi_t\rangle=\alpha_t|0\rangle+\beta_t|1\rangle
\]

Convenção do projeto:
- |0⟩: estado vendedor;
- |1⟩: estado comprador;
- α: amplitude complexa do estado vendedor;
- β: amplitude complexa do estado comprador.

Normalização:

\[
|\alpha_t|^2+|\beta_t|^2=1
\]

Probabilidades internas:

\[
P_{vendedor}=|\alpha_t|^2
\]

\[
P_{comprador}=|\beta_t|^2
\]

Essas probabilidades são inicialmente probabilidades matemáticas internas da representação. Não podem ser interpretadas como probabilidades empíricas de alta ou queda do WIN sem calibração estatística e avaliação fora da amostra.

## 6. Interferência entre fontes de informação

Cada canal pode ser representado por uma amplitude complexa:

\[
z_k=a_ke^{i\phi_k}
\]

Amplitude resultante:

\[
z=\sum_k z_k
\]

Intensidade:

\[
P=|z|^2
\]

Para dois canais:

\[
P=a_1^2+a_2^2+2a_1a_2\cos(\phi_1-\phi_2)
\]

O último termo representa a interferência:
- construtiva: fontes alinhadas reforçam a intensidade resultante;
- destrutiva: fontes em oposição reduzem a intensidade resultante;
- parcial: alinhamento incompleto.

Aplicação ilustrativa: preço sobe, Cumulative Delta perde força, volume financeiro aumenta e o preço deixa de responder proporcionalmente ao fluxo. O modelo procurará representar a deterioração da coerência entre as fontes.

Isso não significa que uma reversão ocorrerá. Divergência ou perda de sustentação não equivalem a previsão confirmada de reversão.

As amplitudes, fases e intensidades devem ser definidas e calibradas por metodologia explícita. Não são probabilidades de mercado por si mesmas.

## 7. Canais de informação

A proposta inicial utiliza cinco canais:

| Canal | Conteúdo | Função |
|---|---|---|
| P | Preço | Momentum e deslocamento |
| F | Fluxo | Desequilíbrio agressor |
| V | Volume | Participação financeira |
| L | Localização | Distância e inclinação da VWAP |
| R | Risco | Volatilidade e expansão |

As variáveis deverão ser normalizadas, preferencialmente para uma escala controlada, como [-1,1], com parâmetros estimados somente no conjunto de treinamento.

### 7.1. Canal P — Preço

Retorno logarítmico:

\[
r_t=\ln\left(\frac{C_t}{C_{t-1}}\right)
\]

Momentum em horizonte h:

\[
M_t^{(h)}=\sum_{j=0}^{h-1}r_{t-j}
\]

Eficiência direcional:

\[
ER_t=
\frac{|C_t-C_{t-n}|}
{\sum_{j=0}^{n-1}|C_{t-j}-C_{t-j-1}|+\epsilon}
\]

O ER diferencia deslocamentos direcionais de movimentos erráticos.

### 7.2. Canal F — Fluxo

Delta:

\[
\Delta_t=V_{comprador,t}-V_{vendedor,t}
\]

Desequilíbrio agressor:

\[
I_t=
\frac{V_{comprador,t}-V_{vendedor,t}}
{V_{comprador,t}+V_{vendedor,t}+\epsilon}
\]

Cumulative Delta:

\[
CD_t=CD_{t-1}+\Delta_t
\]

Na V1, o Cumulative Delta operacional será reiniciado no início de cada sessão.

A qualidade da classificação de negócios agressores é crítica. Se a fonte disponibilizar apenas OHLCV, uma estimativa de Delta não poderá ser tratada como fluxo efetivamente observado. A origem, regra de classificação e limitações dos dados deverão constar no dicionário de dados.

### 7.3. Canal V — Volume financeiro

Volume financeiro:

\[
VF_t=\sum_j P_jQ_j
\]

Anomalia de participação:

\[
Z_{VF,t}=
\frac{\log(VF_t)-\mu_{horário}}
{\sigma_{horário}+\epsilon}
\]

A comparação deverá considerar o mesmo horário de pregões anteriores, evitando comparar horários estruturalmente diferentes da sessão.

### 7.4. Canal L — VWAP

Distância normalizada:

\[
D_{VWAP,t}=
\frac{C_t-VWAP_t}{ATR_t+\epsilon}
\]

Inclinação:

\[
S_{VWAP,t}=
\frac{VWAP_t-VWAP_{t-n}}{n}
\]

A VWAP será intradiária. O TWAP poderá ser estudado posteriormente como variável complementar, sem substituir a VWAP.

### 7.5. Canal R — Volatilidade

Volatilidade realizada:

\[
RV_t=
\sqrt{\sum_{j=0}^{n-1}r_{t-j}^2}
\]

Relação de volatilidade:

\[
VR_t=\frac{RV_{curta,t}}{RV_{longa,t}+\epsilon}
\]

O modelo deverá distinguir compressão, expansão e volatilidade anormal. O VIX poderá entrar em versão posterior como contexto externo, mas não será tratado como medida direta da volatilidade do WIN.

# PARTE III — ESPECIFICAÇÃO MATEMÁTICA QMSI V1

## 8. Construção das amplitudes direcionais

Para cada canal k e estado direcional s, com s=+1 comprador e s=-1 vendedor:

\[
a_{k,s,t}=
\sqrt{w_kq_{k,t}}\,
\sqrt{\sigma\left(\frac{s x_{k,t}}{\tau_k}\right)}
\]

Onde:
- w_k: peso do canal;
- q_{k,t}: qualidade e disponibilidade dos dados;
- τ_k: parâmetro de sensibilidade;
- σ: função logística;
- x_{k,t}: variável normalizada do canal.

Amplitude complexa:

\[
z_{k,s,t}=a_{k,s,t}e^{i\phi_{k,t}}
\]

Agregação:

\[
Z_{s,t}=\sum_k z_{k,s,t}
\]

Intensidade:

\[
I_{s,t}=|Z_{s,t}|^2
\]

Probabilidade direcional interna:

\[
P_{s,t}=
\frac{I_{s,t}}
{I_{+,t}+I_{-,t}+\epsilon}
\]

A soma das probabilidades direcionais deverá ser normalizada e testada numericamente.

As fases φ serão coordenadas matemáticas extraídas dos dados. Não representam fases físicas de partículas. Uma possibilidade de pesquisa é utilizar sinais analíticos derivados da transformada de Hilbert, com implementação causal, atraso conhecido e compensado. Não será permitido utilizar informação futura para construir a fase.

## 9. Matriz de densidade

A proposta inclui uma matriz de densidade para representar estados mistos e coerência reduzida:

\[
\rho_t=
\begin{bmatrix}
|\alpha_t|^2 & \kappa_t\alpha_t\beta_t^*\\
\kappa_t\alpha_t^*\beta_t & |\beta_t|^2
\end{bmatrix}
\]

Com:

\[
0\leq\kappa_t\leq1
\]

A matriz deverá respeitar:
- traço igual a 1;
- semidefinição positiva;
- autovalores reais e não negativos;
- hermiticidade.

O coeficiente κ deverá ser estimado a partir da estabilidade da relação de fase entre canais, com tratamento explícito de dados ausentes. A metodologia de estimação ainda precisa ser formalizada antes da implementação.

## 10. Entropia direcional

Será utilizada entropia de Shannon para medir incerteza entre os dois estados direcionais:

\[
H_t=-p_t\log_2p_t-(1-p_t)\log_2(1-p_t)
\]

Onde p_t=P_comprador.

Interpretação:
- H=0: dominância direcional máxima;
- H=1: máxima ambiguidade entre os dois estados.

Entropia de Shannon não deve ser confundida com entropia de von Neumann. São medidas diferentes.

## 11. Detecção de absorção e exaustão

### 11.1. Eficiência de impacto

\[
PI_t=
\frac{|\Delta P_t|}
{|V_{agressor,t}|+\epsilon}
\]

Volume agressor elevado acompanhado de deslocamento reduzido pode ser compatível com absorção. A escala deverá ser controlada por liquidez, volatilidade, horário e instrumento.

### 11.2. Divergência preço-fluxo

Uma primeira aproximação proposta:

\[
D_t=1-\operatorname{corr}_{rolling}(M_t,I_t)
\]

A implementação deverá acrescentar medidas direcionais explícitas, controle de amostras insuficientes e robustez a correlações instáveis.

### 11.3. Score de exaustão

\[
E_t=
\sigma(
b_0+b_1D_t+b_2A_t+b_3X_t+b_4Z_{VF,t}
)
\]

Onde:
- D_t: divergência preço-fluxo;
- A_t: evidência de absorção;
- X_t: extensão em relação à VWAP;
- Z_VF,t: anomalia de volume financeiro.

Os coeficientes deverão ser estimados no conjunto de treinamento, com regularização. Serão produzidos E_bull e E_bear.

Absorção não implica necessariamente reversão. Uma ordem passiva pode absorver agressão e depois permitir a continuidade do movimento. Essa distinção será testada.

## 12. Motor de transição de estados

Score proposto:

\[
T_t=
\sigma(
c_0+
c_1|\Delta P_{bull,t}|+
c_2(1-C_t)+
c_3D_t+
c_4\Delta H_t
)
\]

Onde:
- C_t: coerência entre canais;
- ΔP_bull,t: variação da probabilidade compradora;
- D_t: divergência preço-fluxo;
- ΔH_t: variação da incerteza.

Os coeficientes serão estimados, não escolhidos apenas para produzir sinais visualmente interessantes.

Faixas iniciais ilustrativas:
- 0,00–0,30: baixa evidência de transição;
- 0,30–0,60: atenção;
- 0,60–1,00: forte evidência de transição.

Esses limites não são definitivos e deverão ser calibrados somente no conjunto de treinamento.

# PARTE IV — ARQUITETURA DE SOFTWARE

## 13. Arquitetura lógica

Fluxo proposto:
1. DATA INGESTION — WIN, OHLCV, negócios, volume agressor.
2. DATA QUALITY & NORMALIZATION — integridade, horários, normalização e dados ausentes.
3. FEATURE ENGINE — preço, fluxo, volume, VWAP e volatilidade.
4. AMPLITUDE ENGINE — estados, amplitudes e fases.
5. INTERFERENCE ENGINE — coerência e interferência.
6. STATE & PROBABILITY ENGINE — entropia, regime e probabilidades.
7. EXHAUSTION ENGINE — absorção e divergência.
8. TRANSITION ENGINE — mudança de regime.
9. OUTPUT & VALIDATION — sinais, métricas, backtesting e auditoria.

Os módulos matemáticos não poderão depender da interface de visualização ou da plataforma de negociação. O mesmo motor deverá funcionar em pesquisa histórica, execução em tempo real e, futuramente, integração com Profit.

## 14. Estrutura de diretórios proposta

    QMSI/
    ├── README.md
    ├── CHANGELOG.md
    ├── pyproject.toml
    ├── configs/
    │   ├── market_win.yaml
    │   ├── features.yaml
    │   └── model.yaml
    ├── data/
    │   ├── raw/
    │   ├── processed/
    │   └── manifests/
    ├── docs/
    │   ├── MATHEMATICAL_FOUNDATIONS.md
    │   ├── QMSI_V1_SPECIFICATION.md
    │   ├── DATA_DICTIONARY.md
    │   ├── METHODOLOGY.md
    │   ├── VALIDATION_PROTOCOL.md
    │   └── DECISION_LOG.md
    ├── src/
    │   └── qmsi/
    │       ├── ingestion/
    │       ├── quality/
    │       ├── features/
    │       ├── amplitudes/
    │       ├── interference/
    │       ├── density_matrix/
    │       ├── probability/
    │       ├── exhaustion/
    │       ├── transitions/
    │       ├── calibration/
    │       └── reporting/
    ├── tests/
    │   ├── unit/
    │   ├── mathematical/
    │   ├── integration/
    │   └── regression/
    ├── research/
    │   ├── experiments/
    │   ├── ablation/
    │   └── notebooks/
    ├── backtesting/
    ├── scripts/
    └── reports/

A estrutura é uma proposta arquitetural, não uma afirmação de que esses arquivos ou módulos já foram criados.

## 15. Saídas do indicador

| Campo | Descrição |
|---|---|
| p_bull_raw | Probabilidade compradora interna |
| p_bear_raw | Probabilidade vendedora interna |
| p_bull_calibrated | Probabilidade compradora calibrada |
| p_bear_calibrated | Probabilidade vendedora calibrada |
| directional_entropy | Incerteza direcional |
| quantum_coherence | Coerência matemática |
| interference_score | Intensidade relativa da interferência |
| exhaustion_bull | Exaustão compradora |
| exhaustion_bear | Exaustão vendedora |
| transition_score | Evidência de transição |
| p_continuation | Probabilidade de continuação |
| p_reversal | Probabilidade de reversão |
| p_neutral | Probabilidade de neutralidade |

As probabilidades de continuação, reversão e neutralidade serão produzidas por uma camada supervisionada e calibrada separadamente:

\[
P_{cont}+P_{rev}+P_{neutral}=1
\]

Não se deve confundir a probabilidade interna de um estado matemático com a probabilidade empírica de um evento futuro.

# PARTE V — HIPÓTESES CIENTÍFICAS

## 16. Hipóteses testáveis

| ID | Hipótese | Teste |
|---|---|---|
| H01 | A interferência entre canais melhora a identificação direcional. | Comparar com modelo sem interferência. |
| H02 | A redução de coerência antecede transições de regime. | Testar antecipação de mudanças de estado. |
| H03 | Divergência entre preço e fluxo identifica exaustão. | Medir eventos posteriores à divergência. |
| H04 | Volume agressor elevado com baixo impacto identifica absorção. | Comparar impacto posterior do preço. |
| H05 | A entropia identifica períodos de maior incerteza. | Comparar com erro de previsão. |
| H06 | O QMSI melhora a previsão de continuação e reversão. | Comparar Brier Score e Log Loss. |
| H07 | O modelo mantém desempenho fora da amostra. | Walk-forward em diferentes períodos. |

### 16.1. H01 — Valor incremental da interferência

Modelo A: QMSI completo, com amplitudes complexas e interferência.

Modelo B: mesmos canais e pesos, mas sem termos cruzados:

\[
\left|\sum_k a_ke^{i\phi_k}\right|^2
\]

versus

\[
\sum_k a_k^2
\]

Se o modelo A não apresentar ganho estatisticamente significativo, a construção complexa não terá demonstrado valor incremental.

### 16.2. H02 — Perda de coerência e transição

Sequência ilustrativa a investigar:
1. mercado em tendência compradora;
2. fluxo começa a divergir;
3. coerência diminui;
4. probabilidade compradora perde dominância;
5. mercado entra em consolidação ou muda de direção.

O teste medirá antecipação, falsos alarmes e tempo entre detecção e confirmação.

### 16.3. H03 — Exaustão versus reversão

Serão avaliados separadamente:
- perda de força do movimento;
- reversão efetiva do preço.

O primeiro evento pode ocorrer sem o segundo. Essa separação é necessária para evitar excesso de sinais.

# PARTE VI — PLANO DE VALIDAÇÃO

## 17. Dataset inicial

| Parâmetro | Configuração proposta |
|---|---|
| Mercado | WIN |
| Granularidade inicial | 1 minuto |
| Teste complementar | 5 minutos |
| Fonte | Dados históricos B3 ou fornecedor autorizado |
| Dados principais | OHLCV e volume financeiro |
| Dados adicionais | Negócios classificados por agressor |
| Referência de valor | VWAP intradiária |
| Horário | Calendário oficial de negociação |
| Timezone | America/Sao_Paulo |

A disponibilidade de Delta real e negócios classificados depende do fornecedor.

### 17.1. Regra de sessão

Todos os acumuladores intradiários deverão começar na abertura da respectiva sessão:
- VWAP;
- TWAP, se incorporado;
- Cumulative Delta;
- volume acumulado;
- estatísticas intradiárias.

Não haverá mistura de acumulações de sessões anteriores.

O histórico poderá ser utilizado para estimar parâmetros sazonais e modelos, mas os acumuladores operacionais serão reiniciados em cada sessão.

### 17.2. Contratos futuros e rolagem

O WIN possui vencimentos e rolagens. O dataset deverá manter:
- identificação do contrato negociado;
- data de vencimento;
- regra de rolagem;
- tratamento de descontinuidades;
- origem dos preços.

Contratos diferentes não deverão ser concatenados sem tratamento de diferenças de preço e volume.

## 18. Separação temporal dos dados

Divisão inicial proposta, em ordem cronológica:
- 60% treinamento;
- 20% validação;
- 20% teste final independente.

O teste final permanecerá bloqueado até a especificação e calibração estarem congeladas.

Posteriormente será aplicado walk-forward:
1. treinar com dados passados;
2. validar no período seguinte;
3. avançar a janela;
4. repetir;
5. consolidar resultados.

Também serão aplicados purging e embargo quando as janelas dos rótulos futuros se sobrepuserem.

## 19. Métricas

| Métrica | Finalidade |
|---|---|
| Brier Score | Qualidade das probabilidades |
| Log Loss | Penalização de previsões incorretas |
| ECE | Erro de calibração |
| Precision | Precisão dos sinais |
| Recall | Capacidade de detectar eventos |
| F1 | Equilíbrio entre precisão e recall |
| AUC-PR | Classificação em classes desbalanceadas |
| Sharpe | Retorno ajustado ao risco |
| Sortino | Retorno ajustado ao risco negativo |
| Max Drawdown | Maior queda acumulada |
| Profit Factor | Ganhos brutos / perdas brutas |

Também serão medidos:
- custos de transação;
- slippage;
- número de operações;
- tempo médio de exposição;
- expectativa por operação;
- sensibilidade a atrasos de execução.

## 20. Testes de robustez

No mínimo:
1. períodos de tendência forte;
2. períodos de lateralização;
3. sessões com volatilidade anormal;
4. dias de divulgação de dados macroeconômicos;
5. mudanças de contrato;
6. diferentes granularidades temporais.

Serão realizados testes de ablação, removendo individualmente os canais P, F, V, L e R, para identificar quais informações contribuem efetivamente.

## 21. Critérios provisórios de aprovação

| Critério | Condição inicial proposta |
|---|---|
| Integridade matemática | Propriedades da matriz de densidade respeitadas |
| Normalização | Probabilidades somam 1 |
| Ausência de look-ahead | Nenhuma variável usa informação futura |
| Calibração | ECE igual ou inferior a 0,05 |
| Ganho preditivo | Melhoria de pelo menos 2% no Log Loss frente ao baseline |
| Robustez | Ganho em pelo menos três janelas walk-forward |
| Evidência estatística | Intervalo de confiança da melhoria exclui zero |
| Backtest | Resultado líquido positivo no teste independente, após custos |

Esses limites são critérios iniciais de engenharia, não leis estatísticas universais. Se não forem atingidos, a versão não será aprovada para operação. Um resultado negativo é um resultado científico válido.

# PARTE VII — TECNOLOGIAS, ROADMAP E DECISÕES

## 22. Stack tecnológica

| Tecnologia | Responsabilidade |
|---|---|
| Python | Linguagem principal |
| NumPy | Álgebra linear e amplitudes complexas |
| SciPy | Processamento de sinais |
| Pandas | Manipulação temporal |
| Polars | Processamento de grandes volumes |
| Scikit-learn | Modelos e calibração |
| Statsmodels | Testes estatísticos |
| PyWavelets | Pesquisa complementar de sinais |
| Matplotlib | Visualização |
| Pytest | Testes automatizados |
| Parquet | Armazenamento histórico |

TensorFlow e PyTorch não serão introduzidos na primeira versão sem justificativa técnica. A prioridade é transparência, reprodutibilidade e auditabilidade.

## 23. Roadmap

### FASE 0 — Especificação científica
Estado: especificação estruturada nesta conversa.

Formalizar hipóteses, equações, variáveis e critérios de aceitação.

### FASE 1 — Data Engineering
Próxima etapa.

Importação, integridade, calendário B3, contratos WIN e normalização.

### FASE 2 — Mathematical Engine
Implementar amplitudes, fases, interferência, matriz de densidade e entropia.

### FASE 3 — Market Intelligence
Desenvolver módulos de fluxo, absorção, exaustão e transição.

### FASE 4 — Probability Engine
Treinar, calibrar e validar probabilidades de continuação, reversão e neutralidade.

### FASE 5 — Backtesting
Walk-forward, comparação com modelos clássicos e avaliação financeira.

### FASE 6 — Integração operacional
Interface, monitoramento em tempo real e posterior avaliação de integração com Profit/NTSL.

## 24. Decisões fundamentais registradas

**Decisão 1 — Não utilizar indicadores prontos como fundamento do modelo.**  
As variáveis serão construídas matematicamente a partir de dados primários. VWAP, Delta e volatilidade serão fontes de informação, não sinais independentes simplesmente somados.

**Decisão 2 — Separar detecção de previsão.**  
Detectar absorção não significa prever reversão. Detectar perda de coerência não significa antecipar uma queda. Cada hipótese terá sua própria validação.

**Decisão 3 — Comparar a matemática quantum-inspired com matemática clássica.**  
Se regressão logística ou outro modelo convencional apresentar resultados melhores, isso deverá ser reconhecido.

**Decisão 4 — Python antes de NTSL.**  
O motor será desenvolvido e validado em Python antes de qualquer tentativa de integração com Profit.

**Decisão 5 — Primeiro ativo: WIN.**  
A primeira avaliação será no Mini-Índice da B3. WDO, IBOV, ações e Bitcoin ficam fora do escopo inicial.

**Decisão 6 — Finalidade combined.**  
O sistema deverá estudar regimes, transições, exaustão, absorção, reversão e continuação, mantendo detecção e previsão como problemas distintos.

# PARTE VIII — EXPERIMENTO COMPARATIVO E CONCLUSÃO

## 25. Classical Market State Model (CMSM)

Além do QMSI, será construído um modelo de referência clássico:

- QMSI: amplitudes complexas, interferência, coerência e matriz de densidade.
- CMSM: evidências clássicas, combinação ponderada e probabilidades convencionais.

Objetivo: descobrir se a representação por amplitudes complexas e interferência acrescenta informação que os modelos convencionais não conseguem capturar.

Esse experimento evita desenvolver uma tecnologia matematicamente sofisticada, mas economicamente inútil.

## 26. Conclusão da pesquisa inicial

O componente mais interessante do QMSI não é simplesmente a probabilidade de compra ou venda. É a possibilidade de quantificar a relação entre coerência, interferência e deterioração do fluxo.

A pesquisa deverá verificar se essa relação antecipa mudanças de comportamento do mercado e se oferece valor incremental em relação a modelos clássicos.

A proposta não promete ganhos e não presume que a inspiração quântica seja superior. O valor do projeto dependerá de testes reproduzíveis, dados de qualidade, controle de vieses e validação fora da amostra.

## 27. Próxima ação aprovada

**Desenvolver a FASE 1 — Data Engineering.**

Entregáveis esperados:
1. contrato de dados WIN;
2. dicionário de variáveis;
3. regras de sessão;
4. tratamento de contratos e rolagens;
5. mecanismos de validação histórica;
6. avaliação da disponibilidade de negócios classificados por agressor;
7. manifesto de origem, período, metodologia e integridade dos dados.

Sem negócios classificados por agressor e sem documentação da fonte, não será permitido afirmar que o sistema está medindo fluxo real.

---

## 28. Histórico e rastreabilidade

| Campo | Registro |
|---|---|
| Projeto | QMSI |
| Documento | Registro consolidado da conversa e especificação V1 |
| Data | 2026-12-11 |
| Mercado | WIN / B3 |
| Plataforma | Python |
| Finalidade | Combined |
| Estado | Especificação; sem implementação |
| Próxima fase | FASE 1 — Data Engineering |
| Repositório | https://github.com/carlos-andrade/QMSI |

**Nota de integridade:** este documento consolida o conteúdo e as decisões técnicas da conversa em formato Markdown. É um registro documental consolidado, não uma transcrição forense com metadados internos de mensagens. Preserva as perguntas, decisões, fórmulas, propostas, ressalvas e próximos passos relevantes.


---

# ADITIVO — DECISÕES CONSOLIDADAS DA QMSI V1 (2026-12-12)

Após o registro original desta conversa, foram aprovadas as seguintes decisões:
- espaço matemático: dimensão complexa 2D, com dois estados direcionais (vendedor/comprador);
- granularidade primária: negócios individuais (tick / trade-by-trade), não barras de 1 minuto;
- natureza: analítica e probabilística, sem execução automática;
- instrumento inicial: WIN;
- repositório de referência dos dados históricos: B3.

A granularidade tick substitui a proposta anterior de barras de 1 minuto como observação primária. Barras poderão ser derivadas posteriormente, sem substituir os eventos originais.

A base B3 encontra-se em atualização. A extração, cópia, ingestão e integração de arquivos WIN pelo QMSI ficam suspensas até a conclusão dessa atualização e autorização para retomada.

A especificação técnica consolidada e prevalente é:
docs/QMSI_ESPECIFICACAO_TECNICA_V1.md

A camada Data Engineering deverá respeitar a granularidade tick, mas o código atualmente existente continua orientado a barras OHLCV. Não declarar ingestão tick implementada nem testes aprovados sem implementação e execução verificáveis.
