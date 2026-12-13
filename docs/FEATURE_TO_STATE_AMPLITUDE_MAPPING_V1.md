# QMSI — Especificação de Pesquisa: Feature-to-State e Amplitude Mapping V1

**Status:** proposta de desenho; não implementada nem aprovada empiricamente.  
**Escopo:** transformar observações causais P/F/V/L/R em representação comparável, mantendo um baseline clássico.  
**Dependência externa:** contrato e release versionado do repositório B3.

## 1. Problema formal

Em cada instante de decisão (t), o QMSI recebe observações de canais com janelas distintas. Para cada canal (c), existe um vetor de features (x_c(t)), metadados temporais (w_c(t)), proveniência (p_c(t)) e máscara de disponibilidade (m_c(t)).

A representação conjunta não deve apagar:
- a janela de observação e sua duração/tipo;
- o instante de decisão e o último evento observado;
- a qualidade temporal (event time/receive time);
- a ausência de canal ou feature;
- a versão da feature e dos parâmetros de cálculo.

Uma linha tabular sincronizada por timestamp não significa que todas as features tenham a mesma exposição temporal.

## 2. Contrato intermediário proposto

Cada feature deve possuir, no mínimo:
- `feature_id`: identificador estável e versionado;
- `channel`: P, F, V, L ou R;
- `value`: valor numérico ou ausente;
- `unit`: unidade física/semântica;
- `window_kind`: TRADE_COUNT, CLOCK_TIME ou SESSION_CUMULATIVE;
- `window_start`, `window_end`, `decision_timestamp`;
- `availability`: AVAILABLE ou motivo explícito de ausência;
- `source_id`, `dataset_version`, `feature_version`;
- `transform_id`: transformação aplicada, se houver.

O catálogo de features deve ser versionado. Alterar semântica, unidade ou janela implica nova versão.

## 3. Normalização sem leakage

Para uma feature (j), a transformação (T_j) é ajustada apenas no conjunto de treino do fold corrente. Validação e teste recebem exclusivamente os parâmetros aprendidos no treino.

Candidatos a avaliar:
- padronização robusta por mediana e IQR;
- transformação de cauda (por exemplo, `asinh`) quando a distribuição e o domínio justificarem;
- normalização por escala economicamente/estatisticamente defensável.

Nenhum método será escolhido por conveniência. Limites, clipping, tratamento de valores extremos e parâmetros devem ser registrados. Features sem variância, sem cobertura mínima ou com semântica não comparável devem ser rejeitadas ou marcadas como indisponíveis, nunca convertidas silenciosamente em zero.

A máscara de missingness deve acompanhar o vetor. Imputação, se algum dia necessária, será aprendida somente no treino e comparada com alternativas sem imputação.

## 4. Dependência e janelas heterogêneas

P/F/V/L/R não são cinco sensores independentes. Há sobreposição semântica entre:
- P e R: preço/retornos;
- F e V: classificação agressora e quantidade;
- P e L: preço e localização relativa à VWAP.

Antes de combinar canais, medir dependência e contribuição incremental. Incluir janela, cobertura e idade da última observação como metadados explícitos quando forem relevantes e disponíveis. Não comparar diretamente uma janela de 60.000 negócios com uma janela fixa de segundos sem declarar essa diferença.

## 5. Baseline clássico obrigatório

O baseline deve usar exatamente:
- as mesmas observações e features disponíveis;
- os mesmos cortes cronológicos;
- as mesmas máscaras e regras de missingness;
- o mesmo horizonte e os mesmos rótulos;
- transformações ajustadas dentro de cada fold;
- controle comparável de capacidade e hiperparâmetros.

Modelos candidatos simples podem incluir regressão logística/softmax regularizada e modelos lineares; modelos mais complexos só entram com justificativa e controle de capacidade. A comparação deve incluir ablação por canal.

## 6. Problema dimensional: C² versus cinco canais

O estado bidimensional atual tem a forma:

[
|psiangle = alpha|0angle + eta|1angle,
qquad |alpha|^2+|eta|^2=1.
]

Um estado puro em C² possui duas populações e uma fase relativa observável; a fase global não tem efeito. Portanto, C² não preserva diretamente cinco canais nem um vetor de features de alta dimensão. Qualquer compressão exige um operador de mapeamento explicitamente definido e avaliado por perda de informação e estabilidade.

Alternativas de pesquisa:
1. manter C² apenas como hipótese binária reduzida, com seleção/compressão aprendida exclusivamente no treino;
2. estudar espaço de Hilbert de dimensão (d>2), com base e observáveis definidos;
3. usar matriz de densidade/misturas para representar heterogeneidade, sem alegar que isso recupera informação descartada;
4. manter embedding clássico real como baseline e controle.

Não escolher dimensão por estética ou conveniência. A decisão exige validação de estabilidade, capacidade e ganho incremental fora da amostra.

## 7. Fase complexa: requisito de não arbitrariedade

A fase (phi) não será atribuída manualmente por canal, nem escolhida para maximizar resultado retrospectivo.

Uma fase candidata precisa:
- derivar de variável observável e causal;
- ter unidade, domínio, invariância e interpretação definidos;
- respeitar o instante de decisão e a ordem temporal;
- possuir versão e parâmetros registrados;
- ser comparada com a mesma representação sem fase;
- demonstrar contribuição incremental em walk-forward/OOS.

Enquanto não houver definição aprovada, o sistema deve operar com baseline real e tratar fase/interferência como pesquisa experimental não habilitada.

## 8. Critérios de aceitação do Amplitude Mapping Engine

A implementação só pode ser iniciada quando:
1. o catálogo de features estiver definido e versionado;
2. as regras de normalização e missingness estiverem formalizadas;
3. a dependência entre canais tiver protocolo de auditoria;
4. dimensão e base do espaço de estados tiverem justificativa;
5. o mapeamento for determinístico e reproduzível;
6. invariantes matemáticos tiverem testes;
7. existir baseline clássico com entradas idênticas;
8. não houver uso de informação posterior ao instante de decisão.

A implementação não será considerada validada por passar testes unitários. Validação de utilidade requer dados reais, desenho cronológico e comparação fora da amostra.

## 9. Riscos e decisões em aberto

- Semântica física e temporal das features ainda precisa ser confirmada no contrato real de release B3.
- Cobertura, dependência e estabilidade empíricas não foram medidas aqui.
- A dimensão C² pode ser insuficiente.
- Fase pode não ter definição útil ou pode não agregar informação.
- Uma representação mais complexa pode apenas sobreajustar.
- Entropia, pureza e coerência são descritores matemáticos; não são automaticamente probabilidades, confiança ou previsões de mercado.

**Decisão provisória:** antes de implementar amplitudes complexas, construir o catálogo/contrato de features e um baseline clássico causal. A complexidade quântica-inspired será adicionada somente como extensão comparável e falsificável.
