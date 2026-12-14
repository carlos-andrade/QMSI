# QMSI — Observáveis operacionais para rotulagem multi-label dos estados V1

**Status:** especificação operacional candidata; sem thresholds aprovados e sem validação WIN.  
**Dependência:** `STATE_LABELING_PROTOCOL_V1.md`, `label_windows.py`, `EXPERIMENT_CONFIGURATION_V1.md`.  
**Princípio:** cada estado é um alvo binário independente. Não há softmax entre os seis estados e não se força exclusividade.

## 1. Contrato temporal comum

Para decisão (t), preditores (X(t)) só podem usar informação recebida/conhecida até (t). O rótulo consulta exclusivamente a janela futura (W(t,H)), definida como ((t,t+H]) ou os próximos (N) negócios válidos. O tipo de horizonte não pode ser misturado no mesmo experimento.

Sejam:
- (P_0): preço de referência em (t), na base de preço configurada;
- (P_i): preços observados na janela futura;
- (d_t in {-1,+1}): direção de referência calculada somente com passado;
- (s_t>0): escala calculada somente com passado;
- (z_i=d_t(P_i-P_0)/s_t): deslocamento futuro normalizado;
- (Delta z_i=z_i-z_{i-1}).

A função de rótulo retorna, por estado, `TRUE`, `FALSE` ou `UNAVAILABLE`, além de motivo, cobertura, janela efetiva e versão da configuração. `AMBIGUOUS` é um estado de adjudicação/qualidade separado; não deve ser confundido com `FALSE`.

Nenhum threshold numérico universal é fixado neste documento. Todos os thresholds, janelas, métodos, escalas e políticas precisam ser declarados em `ExperimentConfig` e congelados antes da avaliação final.

## 2. Observáveis compartilhados

| Símbolo | Definição | Uso | Restrição |
|---|---|---|---|
| (D_H) | deslocamento terminal (z_n) | continuidade/reversão | requer preço terminal válido |
| (E_H) | eficiência direcional (|P_n-P_0|/sum_i|P_i-P_{i-1}|) | persistência/eficiência | indefinida se caminho nulo |
| (A_H) | fração de incrementos alinhados a (d_t) | persistência | política explícita para incrementos zero |
| (M_H) | excursão adversa máxima normalizada | invalidação | depende da base e escala |
| (V_{early},V_{late}) | intensidade por unidade de tempo ou negócio em subintervalos comparáveis | desaceleração | subintervalos precisam de exposição comparável |
| (Q_H) | desequilíbrio agressor classificado ((B-S)/(B+S)) | absorção | indisponível sem classificação válida |
| (C_H) | cobertura agressora ((B+S)/(B+S+U)) | absorção | (U) é quantidade sem lado classificado |
| (R_H) | resposta de preço por quantidade classificada | absorção | só comparar janelas com exposição compatível |
| (J_H) | distância entre vetores de features de subintervalos | transição | transformação e covariância ajustadas no treino |
| (I_H) | evidência de impulso anterior até (t) | exaustão | somente dados conhecidos em (t) |

Para (B+S=0), (Q_H) e (R_H) são indefinidos, não zero. Se a fonte não fornece lado agressor confiável, absorção deve ser `UNAVAILABLE`.

## 3. Definições candidatas por estado

### 3.1 Continuidade

Rótulo positivo quando, em conjunto:
1. (D_H) excede o deslocamento mínimo configurado na direção (d_t);
2. (A_H) satisfaz a persistência mínima configurada;
3. a trajetória não viola a regra de invalidação configurada.

Não basta (P_n>P_0) (ou o inverso). Deslocamento terminal sem persistência pode resultar de uma única excursão.

### 3.2 Desaceleração

Dividir a janela futura em subintervalos comparáveis e estimar intensidade direcional (V) por unidade de exposição, com a mesma unidade nos dois subintervalos. O rótulo positivo exige:
1. direção de referência ainda não invalidada;
2. (V_{late}<V_{early}) segundo diferença mínima configurada;
3. escala/exposição comparável e dados suficientes.

Para horizontes por negócios, intensidade deve ser por negócio; para horizonte de relógio, por unidade de tempo. Não comparar diretamente velocidade por segundo com deslocamento por negócio. Desaceleração não implica reversão.

### 3.3 Absorção

O rótulo positivo exige simultaneamente:
1. (C_H) acima da cobertura mínima configurada;
2. (|Q_H|) acima do desequilíbrio mínimo configurado;
3. resposta (R_H) limitada relativamente à escala e exposição definidas;
4. compatibilidade temporal entre janela de fluxo e janela de resposta do preço;
5. método homogêneo de classificação BUY/SELL dentro da janela.

Uma definição candidata de resposta é deslocamento absoluto normalizado dividido pela quantidade agressora classificada, mas essa razão tem unidade e depende de instrumento, contrato, granularidade e convenção de quantidade. Deve ser normalizada/estratificada por instrumento e exposição antes de ser comparada. Volume alto isolado não satisfaz absorção.

### 3.4 Exaustão

O rótulo positivo exige:
1. impulso anterior (I_H) confirmado até (t);
2. queda futura de persistência/eficiência ou incapacidade de renovar deslocamento, comparada a referência configurada;
3. ausência de evidência suficiente para chamar reversão, caso a regra de exaustão assim o exija.

O estado não pode ser inferido apenas de divergência, volume alto ou ausência de novo extremo. O impulso antecedente e a perda de capacidade são condições distintas.

### 3.5 Transição

Dividir a janela futura em segmentos inicial e final com exposição comparável. Construir vetores de atributos predefinidos (por exemplo direção, eficiência, intensidade, volatilidade e fluxo quando disponível) e medir distância (J_H). O rótulo positivo exige distância superior ao limite configurado e mudança material em ao menos uma dimensão previamente especificada.

A normalização e qualquer covariância usada na distância são ajustadas somente no treino. Não calcular uma distância com features futuras que não pertencem ao contrato do experimento. Transição não indica direção e não implica reversão.

### 3.6 Reversão

O rótulo positivo exige:
1. movimento terminal contrário a (d_t), isto é, (D_H) suficientemente negativo;
2. persistência contrária mínima em (A_H) adaptado à direção oposta;
3. confirmação dentro do horizonte;
4. regra de invalidação predefinida.

Uma excursão contrária que retorna à direção original não é reversão confirmada.

## 4. Sobreposição e adjudicação

Cada estado é rotulado independentemente. Exemplo conceitual permitido: desaceleração=TRUE, absorção=TRUE, reversão=TRUE na mesma janela. Isso não é conflito lógico: os rótulos representam propriedades distintas observadas em uma trajetória.

- `FALSE`: janela completa e evidência suficiente para concluir que o critério não foi satisfeito.
- `UNAVAILABLE`: janela incompleta, dado essencial ausente, fluxo não classificável, escala/direção indisponível ou contrato inválido.
- `AMBIGUOUS`: evidência contraditória ou limítrofe segundo regra de adjudicação congelada.
- `TRUE`: todos os requisitos positivos do estado foram satisfeitos.

Não converter `UNAVAILABLE` ou `AMBIGUOUS` em negativo. Não aplicar softmax aos seis rótulos. Uma classe primária de interface só poderá ser derivada por política separada, sem apagar os rótulos originais.

## 5. Contrato de saída sugerido

Para cada decisão e cada estado, persistir:
- `label_name`;
- `label_value` (TRUE/FALSE/UNAVAILABLE/AMBIGUOUS);
- `reason_code`;
- `decision_timestamp`;
- `label_window_start`, `label_window_end`, `observed_through`;
- `horizon_kind`, `horizon_value`;
- `session_id`, `contract_id`;
- `dataset_version`, `dataset_sha256`;
- `experiment_config_sha256`;
- `criteria_version`;
- observáveis numéricos que sustentam a decisão.

O contrato é append-only: nova revisão de dados ou novo critério gera nova versão de rótulo, nunca sobrescreve silenciosamente o artefato anterior.

## 6. Testes necessários antes do classificador

1. invariantes de causalidade: nenhum preditor com timestamp/knowledge_time posterior a (t);
2. janelas vazias, censuradas, cruzamento de sessão e ausência de preço;
3. lado agressor UNKNOWN, cobertura insuficiente e denominador zero;
4. preço constante, caminho de uma barra e incrementos zero;
5. excursão contrária transitória versus reversão sustentada;
6. desaceleração com unidades/exposições incompatíveis deve falhar fechado;
7. transição com features ausentes e covariância singular;
8. sobreposição simultânea de rótulos sem precedência implícita;
9. revisão/cancelamento conhecido depois de (t) sem reescrever a informação disponível em (t);
10. determinismo: mesmo dataset, config e versão de código produzem o mesmo conjunto de rótulos.

## 7. Gates

**Gate metodológico:** todos os observáveis têm unidade, janela, disponibilidade, regra de ausência e critérios versionados; revisão independente da semântica.

**Gate de engenharia:** testes acima aprovados e saída reproduzível com hash.

**Gate empírico:** prevalência, cobertura, estabilidade por período/regime e sensibilidade a thresholds medidas em dados reais; thresholds escolhidos no treino/validação e teste final intocado.

**Estado:** esta especificação não é uma classificação aprovada, não define valores numéricos e não produz evidência sobre o WIN. É o contrato para implementação e validação posteriores.
