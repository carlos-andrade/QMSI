# QMSI — ESPECIFICAÇÃO TÉCNICA V1

**Projeto:** Quantum Market State Indicator  
**Identificador:** QMSI-SPEC-V1  
**Versão:** 1.0.0  
**Data:** 2026-12-12  
**Mercado inicial:** WIN — Futuro Mini de Ibovespa (B3)  
**Implementação:** Python, computação clássica quantum-inspired  
**Granularidade primária:** negócios individuais (trade-by-trade / tick data)  
**Espaço matemático:** Hilbert complexo de dimensão 2  
**Natureza:** analítica e probabilística; sem execução automática  
**Estado:** especificação consolidada; primitivos matemáticos 2D e canais P/F/V/L/R em implementação descritiva provisória; fases, classificação de mercado, ingestão tick e validação empírica permanecem pendentes.

---

## 1. Objetivo e limites

O QMSI deverá representar o estado direcional observado do WIN, acompanhar sua evolução e estimar probabilidades de eventos e transições em horizontes definidos. O sistema deverá produzir evidências explicáveis e permitir reprodução integral dos cálculos.

O QMSI é **computação clássica inspirada em formalismos matemáticos da mecânica quântica**. Não utiliza hardware quântico, não simula um sistema físico de partículas e não reivindica vantagem por utilizar terminologia quântica.

A V1 é analítica. Não envia ordens, não gerencia posições e não executa estratégias automaticamente. Uma integração futura com Profit/NTSL dependerá de validação independente em Python e de autorização/versionamento próprios.

### 1.1 Decisões aprovadas

| Dimensão | Decisão V1 |
|---|---|
| Instrumento | WIN |
| Representação matemática | Dois estados direcionais em espaço complexo 2D |
| Dados primários | Negócios individuais, em ordem cronológica |
| Natureza | Analítica e probabilística |
| Execução automática | Fora do escopo |
| Fonte histórica de referência | Acervo do repositório B3 |
| Integração atual com B3 | Adiada até a conclusão da atualização da base B3 |

### 1.2 Fora do escopo V1

- execução automática de ordens;
- recomendação financeira ou promessa de rentabilidade;
- pressupor disponibilidade de livro de ofertas Level 2 ou Market-by-Order;
- inferir agressor real quando a fonte não o fornece;
- tratar barras OHLCV como substitutas de negócios individuais;
- misturar contratos WIN de vencimentos diferentes;
- ingerir ou modificar a base B3 enquanto ela estiver em atualização.

---

## 2. Vocabulário e unidade observacional

Neste documento, **tick data** significa cada negócio efetivamente executado (*trade-by-trade*). Não significa apenas a variação mínima de preço (*tick size*) do contrato.

A unidade primária de observação é um evento de negócio. Um negócio pode ter preço, quantidade, instante de ocorrência e identificadores fornecidos pela origem. A existência de lado agressor, identificador sequencial, participante ou informação de livro depende da fonte e não será presumida.

Barras de tempo ou volume poderão ser derivadas posteriormente dos negócios, para visualização, comparação e baselines. Não substituirão a trilha primária de eventos.

A V1 não inclui automaticamente cotações, profundidade de livro, ordens adicionadas/canceladas ou dados Market-by-Order. Esses dados constituem outra classe de evento e exigem contrato próprio.

---

## 3. Perguntas que o QMSI deverá responder

1. Qual é o estado direcional observado do mercado neste instante?
2. A dinâmica predominante está persistindo, desacelerando ou mudando?
3. Há evidência observável compatível com absorção ou exaustão?
4. Quais canais contribuíram para a classificação?
5. Qual é a probabilidade calibrada de continuação, reversão ou neutralidade em horizonte futuro definido?
6. Qual a incerteza, a qualidade dos dados e a confiabilidade estatística da estimativa?

O sistema deverá separar três objetos:

- **estado observado:** descrição/classificação do comportamento presente;
- **score interno:** valor matemático produzido por uma transformação;
- **probabilidade futura calibrada:** frequência/probabilidade estimada de um evento futuro, avaliada fora da amostra.

Esses objetos não são intercambiáveis.

---

## 4. Espaço matemático 2D

### 4.1 Base direcional

O espaço de estados inicial é um espaço de Hilbert complexo bidimensional:

\[
\mathcal{H}=\mathbb{C}^{2}
\]

Com base ortonormal:

\[
|0\rangle=
\begin{bmatrix}1\\0\end{bmatrix},
\qquad
|1\rangle=
\begin{bmatrix}0\\1\end{bmatrix}
\]

Convenção do projeto:

- \(|0\rangle\): componente direcional vendedora;
- \(|1\rangle\): componente direcional compradora.

O estado puro é:

\[
|\psi_t\rangle=\alpha_t|0\rangle+\beta_t|1\rangle
=
\begin{bmatrix}\alpha_t\\\beta_t\end{bmatrix}
\]

com amplitudes complexas \(\alpha_t,\beta_t\in\mathbb{C}\) e normalização:

\[
|\alpha_t|^2+|\beta_t|^2=1
\]

As quantidades \(|\alpha_t|^2\) e \(|\beta_t|^2\) são intensidades/probabilidades internas da representação matemática. **Não são, por definição, probabilidades de queda ou alta futura.**

### 4.2 Limite de interpretação

A dimensão 2 representa somente os dois polos direcionais. Não representa seis regimes de mercado como seis dimensões ou seis estados-base.

Continuidade, desaceleração, absorção, exaustão, transição e reversão serão classes de um motor de classificação separado, construído a partir das evidências dos canais e da evolução temporal do estado 2D.

### 4.3 Fase global e fase relativa

Uma fase global multiplicando todo o vetor não altera as probabilidades de medição. O efeito de interferência depende de diferenças de fase relativas entre contribuições.

A especificação e os testes deverão ser invariantes a uma rotação de fase global. Não atribuir interpretação econômica a uma fase absoluta sem uma definição operacional validada.

---

## 5. Canais de informação

Os cinco canais previstos são mantidos como domínios de evidência. A definição abaixo é a proposta funcional da V1; fórmulas, janelas, escalas, pesos e regras de ausência deverão ser congelados em documentos de metodologia antes de qualquer teste confirmatório.

| Canal | Nome | Evidência principal |
|---|---|---|
| P | Price | Retorno, deslocamento, eficiência e estrutura de preço |
| F | Flow | Volume agressor comprador/vendedor, se comprovado pela fonte |
| V | Volume | Quantidade negociada, volume financeiro e intensidade |
| L | Location | Localização relativa à VWAP e referências intradiárias |
| R | Risk | Volatilidade, dispersão, velocidade e condições de risco |

### 5.1 Canal P — Price

Entradas possíveis:
- preço de cada negócio;
- variação entre negócios;
- retornos em tempo de relógio e em tempo de eventos;
- deslocamento líquido versus caminho percorrido;
- eficiência direcional.

O tratamento deverá considerar negócios repetidos no mesmo preço, saltos entre negócios e microestrutura. O último negócio não deverá ser confundido com preço médio executável.

### 5.2 Canal F — Flow

Entrada preferencial: volume de negócios classificado por agressor pela fonte, com metodologia documentada.

\[
\Delta_t=V^{buy}_t-V^{sell}_t
\]

\[
I_t=\frac{V^{buy}_t-V^{sell}_t}
{V^{buy}_t+V^{sell}_t+\epsilon}
\]

Se o lado agressor não existir ou não for confiável:
- manter o campo como desconhecido;
- não converter desconhecido em zero;
- não fabricar Delta real a partir de OHLCV;
- qualquer classificador estimado deverá ser rotulado como proxy e validado separadamente.

Cumulative Delta, quando disponível, será acumulado por sessão e contrato, reiniciando na abertura de cada sessão.

**Aditivo de implementação — Canal F provisório:** o módulo `src/qmsi/channels/channel_f.py` calcula (Q_B), (Q_S), (Q_U), quantidade classificada (Q_C=Q_B+Q_S), quantidade total (Q_T), fluxo assinado (Q_B-Q_S), cobertura (Q_C/Q_T) e participação desconhecida (Q_U/Q_T). O imbalance é ((Q_B-Q_S)/Q_C) quando (Q_C>0); quando não há quantidade classificada, retorna `None), não zero. Não usa (epsilon) arbitrário para fabricar valor numérico em ausência total de classificação. A semântica é uma implementação operacional provisória, sujeita à consolidação global dos canais.

### 5.3 Canal V — Volume

Separar rigorosamente:
- quantidade/contratos negociados;
- número de negócios;
- volume financeiro;
- tamanho individual do negócio.

A metodologia de volume financeiro deverá usar preço e quantidade conforme as unidades confirmadas no dicionário da fonte. Comparações sazonais deverão controlar o horário da sessão.

### 5.4 Canal L — Location

A referência primária proposta é VWAP intradiária, calculada com negócios válidos e metodologia de preço/volume documentada.

\[
VWAP_t=\frac{\sum_{i\in sessão,\ i\leq t}p_iq_i}
{\sum_{i\in sessão,\ i\leq t}q_i}
\]

A VWAP deverá ser segregada por contrato e sessão. TWAP poderá ser estudada como variável complementar, mas não será requisito da V1.

### 5.5 Canal R — Risk

Investigar:
- volatilidade realizada em janelas de eventos e de tempo;
- dispersão de retornos;
- velocidade do preço;
- expansão e compressão de volatilidade;
- condições de liquidez, quando mensuráveis.

Não misturar janelas de tempo e janelas de quantidade de negócios sem identificá-las. O VIX não é medida direta da volatilidade do WIN e não integra o núcleo obrigatório da V1.

### 5.6 Qualidade e dados ausentes

Cada canal deverá emitir valor, validade, qualidade e motivo de indisponibilidade. Peso zero por ausência não pode ser confundido com evidência neutra. O motor deverá renormalizar somente conforme regra documentada e reportar cobertura dos canais.

---

## 6. Amplitudes complexas e interferência

### 6.1 Contribuições direcionais

Para canal \(k\), direção \(s\in\{-1,+1\}\) e instante/evento \(t\), definir uma contribuição não negativa \(a_{k,s,t}\), dependente de:
- evidência normalizada \(x_{k,t}\);
- qualidade \(q_{k,t}\);
- peso \(w_k\);
- escala \(\tau_k\).

Uma forma candidata, ainda sujeita a validação metodológica, é:

\[
a_{k,s,t}=
\sqrt{w_kq_{k,t}}\,
\sqrt{\sigma\left(\frac{s x_{k,t}}{\tau_k}\right)}
\]

com \(\sigma(u)=1/(1+e^{-u})\).

A escolha de pesos, escalas e normalização será ajustada somente em dados de treinamento, nunca em todo o histórico.

### 6.2 Fases e contribuições complexas

\[
z_{k,s,t}=a_{k,s,t}e^{i\phi_{k,t}}
\]

\[
Z_{s,t}=\sum_k z_{k,s,t}
\]

\[
J_{s,t}=|Z_{s,t}|^2
\]

A expansão de \(J\) contém termos cruzados:

\[
J_{s,t}=\sum_k a_{k,s,t}^2+
2\sum_{j<k}a_{j,s,t}a_{k,s,t}
\cos(\phi_{j,t}-\phi_{k,t})
\]

Os termos cruzados são a contribuição de interferência a ser investigada.

### 6.3 Gate de fase

A fórmula de fase **não está aprovada**. Não se pode escolher fases arbitrárias para produzir resultado desejado.

A pesquisa deverá comparar:
1. baseline sem interferência: \(\sum_k a_k^2\);
2. candidato com fases causais;
3. ablação por canal e por grupo de canais.

Uma transformada de Hilbert convencional aplicada ao vetor completo pode usar amostras futuras nas bordas e no cálculo analítico. Qualquer fase derivada de sinal deverá usar método causal/one-sided, documentar atraso de grupo e demonstrar ausência de look-ahead. Até essa validação, o módulo de fase permanece experimental.

### 6.4 Normalização direcional

Com intensidades agregadas \(J_{sell,t}\) e \(J_{buy,t}\), definir:

\[
N_t=\sqrt{J_{sell,t}+J_{buy,t}}
\]

Quando \(N_t>0\) e estiver numericamente estável, as amplitudes direcionais normalizadas serão:

\[
\alpha_t=\frac{Z_{sell,t}}{N_t},
\qquad
\beta_t=\frac{Z_{buy,t}}{N_t}
\]

Assim:

\[
|\alpha_t|^2+|\beta_t|^2=1
\]

e as intensidades internas são:

\[
p^{internal}_{sell,t}=|\alpha_t|^2
=\frac{J_{sell,t}}{J_{sell,t}+J_{buy,t}}
\]

\[
p^{internal}_{buy,t}=|\beta_t|^2
=\frac{J_{buy,t}}{J_{sell,t}+J_{buy,t}}
\]

O denominador nulo ou numericamente instável deverá gerar estado não informativo/indisponível explicitamente tratado, não um sinal direcional artificial.

As probabilidades internas são propriedades da construção do modelo; não são probabilidades de eventos futuros.

### 6.5 Hipótese de valor incremental

A interferência somente será mantida no núcleo se melhorar, fora da amostra, métricas predefinidas em relação ao modelo com os mesmos canais e sem termos cruzados. A complexidade matemática não é evidência de superioridade.

---

## 7. Matriz de densidade, coerência e entropia

### 7.1 Matriz de densidade

Para estado puro:

\[
\rho_t=|\psi_t\rangle\langle\psi_t|
=
\begin{bmatrix}
|\alpha_t|^2 & \alpha_t\beta_t^*\\
\alpha_t^*\beta_t & |\beta_t|^2
\end{bmatrix}
\]

Para estado misto, \(\rho\) deverá ser construída como mistura estatística documentada de estados ou por método equivalente que preserve:
- hermiticidade: \(\rho=\rho^\dagger\);
- traço unitário: \(\operatorname{Tr}(\rho)=1\);
- semidefinição positiva;
- autovalores reais e não negativos.

Um fator de coerência \(\kappa\) poderá ser investigado:

\[
\rho_t=
\begin{bmatrix}
|\alpha_t|^2 & \kappa_t\alpha_t\beta_t^*\\
\kappa_t\alpha_t^*\beta_t & |\beta_t|^2
\end{bmatrix}
\]

com \(0\leq\kappa_t\leq1\), desde que sua estimação e condições de positividade sejam formalizadas. Não escolher \(\kappa\) apenas para suavizar resultados.

### 7.2 Pureza

\[
\gamma_t=\operatorname{Tr}(\rho_t^2)
\]

Para matriz de densidade 2D válida, \(1/2\leq\gamma\leq1\). Pureza mede a condição matemática do estado representado; não significa diretamente convicção ou qualidade preditiva.

### 7.3 Entropias

Entropia de Shannon das probabilidades direcionais internas:

\[
H_S=-p_{buy}\log_2p_{buy}-p_{sell}\log_2p_{sell}
\]

Entropia de von Neumann:

\[
S_{vN}=-\operatorname{Tr}(\rho\log\rho)
\]

São medidas distintas. Devem ser calculadas e nomeadas separadamente. A entropia de Shannon de classes futuras calibradas também será uma medida separada, se utilizada.

---

## 8. Estados de mercado e classificação

O classificador de regimes será separado do espaço direcional 2D.

| Estado | Definição operacional a formalizar |
|---|---|
| Continuidade | Persistência da dinâmica direcional segundo critérios temporais e de deslocamento predefinidos |
| Desaceleração | Redução mensurável da intensidade/eficiência sem confirmação de reversão |
| Absorção | Agressão relevante com resposta de preço limitada, controlando liquidez, volatilidade e contexto |
| Exaustão | Perda sustentada da capacidade de continuação, com evidências múltiplas e invalidação explícita |
| Transição | Mudança estatisticamente relevante da configuração de estado/regime |
| Reversão | Mudança direcional confirmada por regra de preço e horizonte previamente definidos |

A especificação de cada classe deverá conter: entradas, janela, limiar, condição de início, condição de término, invalidação, tolerância, rótulo de treinamento e tratamento de eventos ambíguos.

Regras fundamentais:
- desaceleração não implica reversão;
- absorção não implica reversão;
- transição não implica reversão;
- exaustão não implica que o preço já tenha revertido;
- correlação entre canais não prova causalidade.

Os critérios finais de rotulagem ainda são uma pendência metodológica e devem ser congelados antes dos testes confirmatórios.

---

## 9. Absorção e exaustão

### 9.1 Eficiência de impacto

Uma medida candidata:

\[
PI_t=\frac{|\Delta P_t|}
{|V^{agressor}_t|+\epsilon}
\]

A unidade, janela e escala devem ser controladas por contrato, horário, liquidez e volatilidade. PI baixo isoladamente não comprova absorção.

### 9.2 Evidência de absorção

Exigir conjuntamente:
- volume agressor confiável e suficientemente elevado;
- deslocamento de preço baixo em relação a referência condicional;
- janela e contexto definidos;
- persistência mínima ou evidência complementar;
- controle por horário, volatilidade e liquidez.

Se agressor não estiver disponível, o estado deve ser “não avaliável com fluxo observado”, não absorção confirmada.

### 9.3 Exaustão

Exaustão deverá ser modelada como perda de capacidade de continuação, não como sinônimo de divergência. Pode combinar:
- redução de eficiência direcional;
- deterioração da resposta do preço ao fluxo;
- mudança de volume/participação;
- extensão relativa a referências intradiárias;
- alteração de coerência e entropia.

Pesos e limiares serão estimados no treino e validados fora da amostra. Serão mantidas classes direcionais de exaustão compradora e vendedora quando os rótulos permitirem.

---

## 10. Probabilidades futuras e horizontes

A previsão será um componente separado da representação 2D.

A camada preditiva estimará, em horizonte futuro explicitamente configurado, probabilidades de:
- continuação;
- reversão;
- neutralidade.

\[
P(continuação)+P(reversão)+P(neutralidade)=1
\]

A previsão utilizará apenas dados disponíveis no instante da decisão. O alvo será definido por eventos futuros observados depois desse instante, sem contaminar as variáveis de entrada.

A unidade tick exige definir horizontes em:
- número de negócios subsequentes;
- tempo de relógio;
- ou ambos, como avaliações paralelas.

Os valores de horizonte, barreiras de retorno, custos e regra de neutralidade **não estão aprovados nesta especificação**. Devem ser definidos no protocolo de validação antes de treinar o modelo. Não escolher horizontes retrospectivamente pelo melhor resultado.

Probabilidades serão calibradas em dados de validação separados do treino. A calibração deverá ser avaliada em teste cronológico independente.

---

## 11. Contrato de dados tick

### 11.1 Campos mínimos desejados

| Campo | Obrigatoriedade | Descrição |
|---|---|---|
| event_timestamp | Obrigatório | Instante do negócio na origem, com timezone ou regra inequívoca |
| symbol | Obrigatório | WIN |
| contract | Obrigatório | Contrato/vencimento efetivo |
| price | Obrigatório | Preço executado |
| quantity | Obrigatório | Quantidade negociada e unidade |
| source_id | Obrigatório | Identificador da fonte/lote |
| trade_id | Condicional | Identificador único, se fornecido |
| sequence_number | Condicional | Sequência da origem, se fornecida |
| aggressor_side | Opcional | Buy/Sell/Unknown, somente se documentado |
| aggressor_method | Condicional | Metodologia/classificação da agressão |
| receive_timestamp | Recomendado | Instante de recepção pelo fornecedor/cliente |
| event_action | Condicional | Correção/cancelamento, se a origem disponibilizar |
| raw_payload_reference | Recomendado | Referência ao registro bruto original |

Não preencher campos opcionais ausentes com valores inventados. Unknown deve ser distinto de Sell, Buy e zero.

### 11.2 Ordenação e duplicidade

A ordem deverá respeitar sequence_number da origem quando disponível. Na ausência dele, usar event_timestamp e regra determinística documentada, sem alegar que a ordem intratimestamp é conhecida quando não for.

Duplicidade será avaliada por identificador/sequence da fonte e pelas chaves que a fonte efetivamente garante. Não deduplicar apenas por timestamp, preço e quantidade sem comprovar que essa combinação identifica unicamente um negócio.

### 11.3 Correções e cancelamentos

Se a fonte transmitir correções/cancelamentos, preservar evento original e evento corretivo com vínculo e trilha de auditoria. Não apagar silenciosamente negócios anteriores. A semântica exata dependerá do formato real da fonte.

### 11.4 Tempo

- timezone de referência do mercado: America/Sao_Paulo;
- armazenar instantes de forma inequívoca, preferencialmente UTC, preservando timezone e precisão de origem;
- documentar precisão temporal e latência;
- distinguir event time de receive time;
- não ordenar eventos apenas pelo horário de recepção se houver timestamp/sequência de origem confiável;
- não inferir precisão de microssegundos/nanossegundos sem suporte da fonte.

### 11.5 Contratos e sessões

Cada negócio deverá pertencer a contrato e sessão explicitamente identificados. Mudança de vencimento não poderá ser misturada como se fosse o mesmo instrumento. Séries contínuas ajustadas não substituem contratos individuais.

VWAP, Cumulative Delta e todos os acumuladores intradiários serão reiniciados na abertura de cada sessão, segregados também por contrato. O calendário deverá ser versionado e considerar sessões especiais.

---

## 12. Fonte de dados e dependência B3

O repositório https://github.com/carlos-andrade/B3 foi escolhido como fonte de referência do acervo histórico WIN.

**Estado operacional em 2026-12-12:** a base do repositório B3 está em atualização. Por decisão do responsável pelo projeto, o QMSI não deverá iniciar agora a extração, cópia, ingestão ou integração de arquivos. A prioridade é concluir o trabalho no B3.

Quando houver autorização para retomar:
1. inventariar os arquivos WIN disponíveis;
2. identificar um arquivo real de negócios individuais;
3. verificar formato, layout, cobertura, contratos, timestamps, sequência, unidades e campos de agressão;
4. revisar proveniência, certificação, licença e termos de uso;
5. escolher amostra piloto;
6. mapear para o contrato QMSI;
7. só então implementar adaptador e testes.

A escolha do repositório B3 como fonte não comprova, por si só, que exista um arquivo tick WIN completo, certificado ou adequado ao modelo.

---

## 13. Arquitetura de software

A implementação será modular, tipada, testável e independente de plataforma.

### 13.1 Fluxo lógico

1. **Tick Ingestion:** leitura de arquivos/streams autorizados.
2. **Raw Preservation & Manifest:** preservação, hash e proveniência.
3. **Tick Quality:** esquema, tempo, duplicidade, ordenação e unidades.
4. **Session & Contract Engine:** calendário, sessão e vencimento.
5. **Feature/Channel Engine:** P, F, V, L e R.
6. **Amplitude Engine:** contribuições direcionais complexas.
7. **Interference Engine:** termos cruzados e comparação sem interferência.
8. **Density/Entropy Engine:** matriz de densidade, pureza e entropias.
9. **Market State Engine:** seis classes de regime.
10. **Prediction & Calibration:** probabilidades futuras e calibração.
11. **Validation & Research:** walk-forward, ablação, robustez e baselines.
12. **Reporting:** estado, evidências, qualidade e limitações.

### 13.2 Organização proposta

A estrutura abaixo é alvo arquitetural, não inventário de arquivos já implementados. Deve evoluir sem apagar o código válido existente.

~~~text
QMSI/
├── config/
│   ├── market_win.yaml
│   ├── channels.yaml
│   └── model.yaml
├── data/
│   ├── raw/
│   ├── quarantine/
│   ├── processed/
│   └── manifests/
├── docs/
│   ├── QMSI_ESPECIFICACAO_TECNICA_V1.md
│   ├── DATA_ENGINEERING_V1.md
│   ├── MATHEMATICAL_FOUNDATIONS.md
│   ├── DATA_DICTIONARY.md
│   ├── VALIDATION_PROTOCOL.md
│   └── DECISION_LOG.md
├── src/qmsi/
│   ├── data/
│   │   ├── data_contract.py
│   │   ├── tick_contract.py
│   │   └── session.py
│   ├── channels/
│   │   ├── channel_p.py
│   │   ├── channel_f.py
│   │   ├── channel_v.py
│   │   ├── channel_l.py
│   │   └── channel_r.py
│   ├── core/
│   │   ├── amplitudes.py
│   │   ├── quantum_state.py
│   │   ├── interference.py
│   │   ├── density_matrix.py
│   │   ├── coherence.py
│   │   └── entropy.py
│   ├── engine/
│   │   ├── market_state.py
│   │   ├── absorption.py
│   │   ├── exhaustion.py
│   │   ├── transition.py
│   │   └── prediction.py
│   ├── baseline/
│   ├── validation/
│   └── reporting/
├── tests/
│   ├── unit/
│   ├── mathematical/
│   ├── integration/
│   └── regression/
├── research/
├── backtesting/
├── scripts/
├── main.py
└── pyproject.toml
~~~

---

## 14. Saídas analíticas

A saída deverá distinguir:

| Campo | Significado |
|---|---|
| directional_state | Estado interno 2D |
| p_buy_internal | Intensidade interna compradora |
| p_sell_internal | Intensidade interna vendedora |
| market_regime | Classe de regime observada |
| p_continuation | Probabilidade futura calibrada |
| p_reversal | Probabilidade futura calibrada |
| p_neutral | Probabilidade futura calibrada |
| coherence | Medida matemática de coerência definida |
| purity | \(\operatorname{Tr}(\rho^2)\) |
| shannon_entropy | Entropia de Shannon da distribuição indicada |
| von_neumann_entropy | Entropia da matriz de densidade |
| interference | Contribuição dos termos cruzados |
| absorption_evidence | Evidência e disponibilidade para absorção |
| exhaustion_evidence | Evidência direcional de exaustão |
| transition_score | Score de transição |
| horizon | Horizonte exato da previsão |
| data_quality | Cobertura, validade e limitações dos canais |
| model_version | Versão de código, parâmetros e modelo |

Nenhuma probabilidade futura poderá ser apresentada sem horizonte, definição de alvo, versão do modelo e estado de calibração.

---

## 15. Hipóteses científicas

| ID | Hipótese | Comparação necessária |
|---|---|---|
| H1 | Interferência acrescenta informação às mesmas entradas combinadas convencionalmente. | Mesmo conjunto de canais com e sem termos cruzados |
| H2 | Coerência relaciona-se com persistência ou instabilidade. | Métricas de persistência e transição |
| H3 | Divergência entre canais ajuda a detectar mudança de dinâmica. | Baseline sem divergência |
| H4 | Fluxo, volume e deslocamento identificam absorção melhor que regras de referência. | Regras clássicas e eventos rotulados |
| H5 | Entropia acrescenta informação sobre incerteza/transição. | Modelo sem entropia |
| H6 | O modelo melhora previsões probabilísticas frente aos baselines. | Brier, Log Loss e calibração |
| H7 | O desempenho generaliza para períodos e regimes não utilizados no desenvolvimento. | Walk-forward e teste final |

Cada hipótese terá hipótese nula, variáveis, alvo, horizonte, baseline, métrica primária, critério de rejeição e controle de múltiplas tentativas. Resultados negativos serão preservados.

---

## 16. Protocolo de validação

Obrigatório antes de qualquer alegação de vantagem:

- divisão cronológica treino/validação/teste;
- walk-forward;
- teste fora da amostra;
- purging/embargo quando houver sobreposição de rótulos/horizontes;
- controle de look-ahead, leakage e repainting;
- ablação de canais, fases, interferência, coerência e entropia;
- robustez por horário, volatilidade, liquidez e vencimento;
- sensibilidade a parâmetros;
- controle de múltiplas tentativas e seleção retrospectiva;
- baseline clássico com as mesmas entradas;
- custos, taxas, spread, latência e slippage quando houver avaliação econômica.

### 16.1 Métricas probabilísticas

- Brier Score;
- Log Loss;
- Expected Calibration Error (ECE);
- precisão, recall e matriz de confusão;
- curvas de confiabilidade por classe e horizonte.

ECE ≤ 0,05 é meta de pesquisa, não garantia nem critério isolado.

### 16.2 Métricas financeiras

Quando a análise econômica estiver autorizada:
- expectativa líquida;
- Profit Factor;
- drawdown;
- Sharpe e Sortino;
- ganho/perda;
- giro;
- custos e slippage.

A V1 não será aprovada apenas por acurácia, lucro bruto ou taxa de acerto.

---

## 17. Engenharia, invariantes e testes

Testes matemáticos obrigatórios:
- normalização do vetor de estado;
- invariância a fase global;
- probabilidades internas finitas e somando 1;
- hermiticidade de \(\rho\);
- traço unitário;
- positividade/autovalores não negativos;
- pureza no intervalo matematicamente permitido;
- entropias finitas e limites esperados;
- comportamento definido para canal ausente, denominador zero e estado degenerado.

Testes de dados:
- timestamp e timezone;
- ordenação e sequência;
- duplicidade segundo identidade da fonte;
- preço e quantidade válidos;
- contrato e sessão;
- eventos de correção/cancelamento;
- reinício de acumuladores por sessão/contrato;
- preservação de dados desconhecidos.

Registrar seeds, versões, parâmetros, ambiente, hash dos dados, calendário e commit do código.

---

## 18. Estado real da implementação em 2026-12-12

O repositório contém um esqueleto inicial em Python:
- src/qmsi/data_contract.py: contrato/validação inicial de barras OHLCV;
- src/qmsi/session.py: associação de registros a calendário versionado;
- tests/test_data_contract.py;
- tests/test_session.py;
- pyproject.toml com pandas e pytest;
- documentação de Data Engineering.

**Limitação importante:** os módulos atuais são orientados a barras OHLCV. Não implementam ainda o contrato de negócios individuais, ingestão tick, canais, amplitudes, fases, interferência, matriz de densidade, classificação de regimes ou previsão calibrada.

A escolha de granularidade tick altera o alvo técnico da camada de dados. O código existente será preservado como protótipo/infraestrutura auxiliar até revisão e testes; não será declarado compatível com tick sem adaptação explícita.

Os testes existentes foram identificados no repositório, mas não são declarados aprovados por esta especificação. A execução real da suíte deverá ser registrada separadamente.

---

## 19. Roadmap e gates de aprovação

| Fase | Entregável | Gate |
|---|---|---|
| 0 | Especificação técnica V1 | Decisões e pendências documentadas |
| 1 | Atualização do acervo B3 e seleção posterior de arquivo tick WIN | Autorização e amostra real identificada |
| 2 | Contrato tick, proveniência e qualidade | Testes de dados aprovados |
| 3 | Canais P/F/V/L/R | Fórmulas, janelas e ablação definidas |
| 4 | Núcleo 2D e amplitudes | Invariantes matemáticos aprovados |
| 5 | Fases e interferência | Fase causal definida e ganho incremental testado |
| 6 | Estados de mercado | Rótulos e critérios objetivos congelados |
| 7 | Probabilidade e calibração | Teste temporal e calibração aprovados |
| 8 | Validação integrada | Robustez e baselines documentados |
| 9 | Interface analítica | Saídas explicáveis e auditáveis |

Nenhuma fase posterior será considerada concluída apenas pela criação de arquivos. Cada gate exige evidência e testes.

---

## 20. Pendências que não devem ser inventadas

1. Formato, localização e cobertura real dos negócios WIN no repositório B3.
2. Precisão e semântica dos timestamps.
3. Identificadores/sequence disponíveis e política de correções.
4. Disponibilidade e metodologia de agressor.
5. Unidade e semântica de quantidade e volume financeiro.
6. Calendário de sessões e tratamento de leilões.
7. Fórmulas finais de normalização dos canais.
8. Construção causal das fases.
9. Estimador de coerência e matriz de densidade mista.
10. Critérios objetivos de rótulos dos seis regimes.
11. Horizontes e barreiras dos eventos futuros.
12. Baselines, métricas primárias e limiares de aprovação por hipótese.

Essas pendências serão resolvidas com evidência, decisões versionadas e testes, não por suposição.

---

## 21. Princípio de aprovação da QMSI V1

**MATEMÁTICA CORRETA. IMPLEMENTAÇÃO VERIFICÁVEL. DADOS RASTREÁVEIS. VALIDAÇÃO INDEPENDENTE. VANTAGEM ESTATÍSTICA DEMONSTRADA.**

A QMSI deverá provar que sua representação 2D, seus canais e a interferência oferecem informação incremental robusta. Se não superar modelos clássicos equivalentes, a arquitetura deverá ser simplificada ou a hipótese rejeitada.

**Estado final desta especificação:** decisões estruturais V1 consolidadas; implementação tick e matemática pendentes; atualização do repositório B3 respeitada e não interferida.


---

## 22. Aditivo — auditoria efetiva da fonte B3 (2026-12-12)

A inspeção direta do repositório B3 foi concluída no snapshot da branch main cujo commit observado foi 944b763ce4f270a9e335ab645841bd5737d955b2. O relatório detalhado está em docs/B3_SOURCE_AUDIT_QMSI_2026-12-12.md.

### 22.1 Resultado de disponibilidade

O acervo B3 contém evidência de WIN diário por vencimento em amostras BDI, mas não contém, no estado auditado, uma fita de negócios individuais gratuita e autorizada.

A amostra BDI de 25/11/2026 possui uma linha diária para WINZ26 com abertura, mínima, máxima, média, fechamento, ajuste, ofertas, quantidade de negócios, quantidade de contratos e volume financeiro. O arquivo de posições em aberto possui três linhas de contratos. O manifesto classifica os CSVs como amostra derivada do texto indexado do PDF, não como arquivo bruto nem parser executado sobre o PDF binário, e marca a amostra como SAMPLE_ONLY_NOT_FULLY_RECONCILED.

As amostras de 2020–2022 examinadas mostram estatísticas agregadas WIN. As primeiras amostras detalhadas por vencimento confirmadas no dossiê B3 aparecem em 15/12/2023, com confirmações posteriores em 2024, 2025 e 2026. A cobertura diária integral não está certificada.

### 22.2 Ausência de granularidade tick

Nenhuma das amostras BDI examinadas contém uma linha por negócio, timestamp de cada execução, trade_id, sequência individual ou classificação agressora por negócio. BVBG.086.01 e BVBG.187.01 são relatórios diários/EOD; as amostras consultadas não comprovam granularidade trade-by-trade.

COTAHIST_A2020 e COTAHIST_A2021 examinados não forneceram registros WIN nos filtros e critérios documentados no repositório B3.

Portanto, BDI diário não pode ser usado como substituto de tick. Não sintetizar negócios a partir de contagens ou volumes agregados.

### 22.3 Governança de aquisição

A matriz de fontes gratuitas do repositório B3 exclui UP2DATA contratado, Nelogica Data Solution, UMDF e distribuidores pagos. A decisão de exclusividade também exige origem B3 para observações quantitativas.

A documentação que identifica a Nelogica como fonte tecnicamente capaz de fornecer tick-by-tick é descoberta de mercado, não autorização de aquisição no escopo gratuito e exclusivo B3. Não usar essa fonte sem alteração explícita da política do projeto.

Pesquisa por Pregão permanece bloqueada para coleta automatizada; BDI PDF/Acervo exige consulta/download manual; BDI Table API e COTAHIST Daily permanecem REVIEW_REQUIRED. A Issue #97 continua aberta. A automação recorrente de descoberta WINFUT descrita no B3 pesquisa fontes, mas não realiza ingestão.

### 22.4 Consequência para a V1

A granularidade tick continua sendo a decisão de produto. A fonte primária tick, porém, está pendente. O QMSI pode avançar com contrato canônico, validação de eventos, sessão e núcleo matemático independente da origem. Testes sintéticos comprovam invariantes e lógica de software, não qualidade do mercado nem capacidade preditiva.

O BDI diário poderá ser mantido como referência EOD independente em etapa futura, se os direitos aplicáveis forem confirmados. Não deverá alimentar os canais intradiários como se fosse uma sequência de negócios.

### 22.5 Implementação iniciada

Foi criado src/qmsi/tick_contract.py com:
- evento imutável TickEvent;
- timestamps timezone-aware normalizados para UTC;
- preço e quantidade em Decimal finito e positivo;
- contrato/vencimento explícito;
- agressor UNKNOWN por padrão;
- BUY/SELL exigem metodologia de classificação;
- sequence_number opcional e não negativo;
- correção/cancelamento exigem referência ao negócio original.

Foram criados testes sintéticos em tests/test_tick_contract.py e assign_tick_sessions em src/qmsi/session.py para associar eventos event_timestamp a calendários versionados com intervalos [open, close). Não existe ainda adapter B3, parser, ingestão real ou dataset tick.

### 22.6 Estado de validação

Na verificação local isolada, 21 testes passaram: 13 testes do contrato tick, 1 teste novo de sessão tick e 7 testes existentes de contrato OHLCV/sessão reproduzidos a partir do snapshot consultado. Essa execução não foi uma execução de GitHub Actions nem substitui uma execução direta da suíte no checkout do repositório. O resultado deve ser tratado como verificação local isolada.

**Gate mantido:** não treinar, calibrar ou declarar desempenho empírico da QMSI com a amostra BDI diária. A validação tick só começa após obtenção de arquivo B3 original, gratuito, autorizado, com negócios individuais e layout verificável.


---

## ADITIVO — IMPLEMENTAÇÃO INICIAL DO CANAL P (PRICE)

**Data:** 2026-12-12  
**Estado:** features descritivas implementadas; score, normalização e amplitudes pendentes.

Foi criado `src/qmsi/channels/channel_p.py`, com a função `calculate_price_features` e o tipo imutável `PriceFeatures`. A função opera sobre os últimos N negócios, incluindo o evento corrente, dentro de um único símbolo, contrato e sessão explicitamente informada pelo chamador.

Features implementadas:
- deslocamento líquido (D=p_N-p_1);
- caminho absoluto (L=\sum_{i=2}^{N}|p_i-p_{i-1}|);
- eficiência assinada (E_s=D/L), se (L>0);
- eficiência direcional (E_d=|E_s|);
- retorno logarítmico (R=\ln(p_N/p_1));
- variação realizada em tempo de eventos (RV=\sum_{i=2}^{N}[\ln(p_i/p_{i-1})]^2);
- contagem de variações de preço nulas;
- contagem de empates de timestamp sem sequence_number disponível.

A função não ordena eventos, não mistura contratos, não usa dados posteriores ao último evento e não produz score direcional ou probabilidade futura. Quando o caminho é zero, as eficiências são zero e o campo path_length preserva a distinção entre ausência de movimento e trajetória com movimento líquido nulo.

Documentação específica: `docs/CHANNEL_P_PRICE_V1.md`. Testes sintéticos: `tests/test_channel_p.py`.

**Limitação:** a gravação dos arquivos no GitHub foi confirmada; a execução da suíte no ambiente do repositório não foi realizada nesta etapa. Não declarar os testes aprovados até executar pytest no checkout. O canal ainda não foi avaliado com dados reais do WIN.


---

## Aditivo de engenharia — Canal V (Volume), 2026-12-12

O Canal V possui implementação operacional provisória em \`src/qmsi/channels/channel_v.py\`. A interface estrita \`calculate_scoped_volume_features\` calcula, sobre os últimos N negócios contínuos e calendarizados: número de negócios, quantidade total, média e mediana de quantidade por negócio, maior quantidade individual, participação do maior negócio e HHI da distribuição de quantidade por negócio.

\[
Q=\sum_i q_i,\quad \bar q=Q/N,\quad S_{max}=q_{max}/Q
\]

\[
HHI_Q=\sum_i(q_i/Q)^2,\qquad 1/N\leq HHI_Q\leq1
\]

A saída mantém quantidades em \`Decimal\`. A janela não mistura sessões, segmentos, calendários, símbolos ou contratos; aceita somente negociação contínua e exige sequência para ordenar timestamps iguais. Correções e cancelamentos permanecem bloqueados até reconciliação explícita.

**Limites:** Canal V não calcula volume financeiro, não identifica participantes, não classifica absorção/exaustão e não gera score ou previsão. Quantidade de contratos não será convertida em notional sem confirmação documental das unidades e do multiplicador aplicável. O Canal F decompõe quantidade por agressor; o Canal V caracteriza atividade e distribuição de tamanho. Essas saídas compartilham a mesma quantidade-base e não devem ser tratadas como evidências independentes sem análise de redundância.

A implementação e seus testes são provisórios, baseados em fixtures sintéticas. Não existe validação empírica em feed real do WIN.


---

## Aditivo de engenharia — Canal L (Location), 2026-12-12

O Canal L possui implementação operacional provisória em `src/qmsi/channels/channel_l.py`. A função `calculate_scoped_location_features` calcula VWAP cumulativa por sessão a partir de negócios contínuos válidos, além da distância absoluta e relativa do último preço à VWAP.

[
VWAP_t=\frac{\sum_{i=1}^{n}p_iq_i}{\sum_{i=1}^{n}q_i}
\qquad
D_t=P_t-VWAP_t
\qquad
d_t=\frac{P_t-VWAP_t}{VWAP_t}
]

O acumulador reinicia por sessão e contrato, atravessa segmentos contínuos da mesma sessão sem reiniciar e exclui eventos de leilão. O evento mais recente precisa ser contínuo. A entrada não pode misturar sessão, calendário, símbolo, contrato ou fonte. Correções e cancelamentos são rejeitados até reconciliação.

A interface exige `session_stream_complete=True`, declaração do chamador de que a trilha fornecida é completa desde a abertura até o último negócio. O módulo não consegue provar a completude; isso depende da aquisição, proveniência e reconciliação.

A V1 não calcula inclinação ou evolução temporal da VWAP. Essa extensão exige janela temporal explícita e sincronização causal. Não calcula volume financeiro, não usa TWAP e não produz score, amplitude, classificação de estado ou probabilidade futura. Os testes são sintéticos; não há validação empírica em feed real do WIN.


---

## Aditivo de engenharia — Canal R (Risk), 2026-12-13

O Canal R possui implementação descritiva provisória em `src/qmsi/channels/channel_r.py`, com testes sintéticos em `tests/test_channel_r.py`. A função `calculate_scoped_risk_features` exige duração explícita e seleciona negócios na janela causal `(t-\Delta t,t]`, dentro do segmento contínuo mais recente.

Features:
- semivariância negativa e positiva dos retornos logarítmicos, ambas divididas pelo total de retornos observados;
- semideviações correspondentes;
- participação negativa na semivariância total, indefinida quando não há variação;
- drawdown máximo pico-vale, calculado apenas dentro da janela;
- maior módulo de retorno logarítmico entre negócios adjacentes.

O Canal R não estima VaR, Expected Shortfall, risco futuro, volatilidade condicional, score ou probabilidade. A duração da janela ainda não foi calibrada. Não atravessa segmentos, sessões, contratos ou fontes; exige warm-up integral e rejeita correções/cancelamentos.

**Controle de redundância:** para a mesma sequência de retornos, a soma das semivariâncias de R equivale à variação realizada de P dividida pelo número de retornos. Assim, semivariâncias não são informação nova independente; o aspecto potencialmente incremental está na assimetria negativa/positiva e no drawdown, que preserva a ordem da trajetória. Isso precisa ser testado por ablação e comparado com baselines clássicos.

**Estado:** código e testes sintéticos adicionados ao repositório. A execução da suíte completa em CI ainda precisa ser confirmada. Não há validação empírica em dados reais do WIN.


---

## Aditivo — Dependência entre canais P/F/V/L/R, 2026-12-13

Foi criado `docs/CHANNEL_DEPENDENCE_PROTOCOL_V1.md` e implementado o diagnóstico descritivo `src/qmsi/validation/channel_dependence.py`. A função `calculate_pairwise_dependence` exige DataFrame numérico com índice temporal UTC, único e crescente; retorna Pearson, Spearman, número de pares completos, cobertura e status. Não calcula p-valores nem inferência causal.

O protocolo exige sincronização por instante de decisão, uso estritamente causal, metadados de janela, fonte, contrato, sessão, calendário, versão e cobertura. P/F/V usam janelas por contagem de negócios, R usa janela de tempo e L acumula desde a abertura; por isso, as observações não podem ser correlacionadas sem alinhamento temporal explícito.

Relações a controlar:
- P/R: para a mesma sequência de retornos, a soma das semivariâncias de R é exatamente a variação realizada de P dividida pelo número de retornos. Não é informação independente.
- F/V: compartilham quantidade por negócio; dependência mecânica deve ser avaliada.
- P/L: preço recente e localização relativa à VWAP cumulativa usam horizontes diferentes.
- P/R: drawdown depende da ordem da trajetória e precisa provar incremento sobre features P.

O módulo é infraestrutura metodológica, não resultado de pesquisa. O mínimo de 30 pares é guarda computacional, não suficiência estatística. Dependência serial, janelas sobrepostas, múltiplas comparações e mudanças de regime exigem inferência própria e validação walk-forward.

**Gate:** ainda não liberar amplitudes definitivas. Primeiro estabelecer snapshots sincronizados e aplicar o protocolo em dados WIN reais, gratuitos e autorizados. A fonte tick real continua pendente.
