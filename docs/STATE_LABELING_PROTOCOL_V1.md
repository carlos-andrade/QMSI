# QMSI — Protocolo de rotulagem temporal de estados V1

**Status:** especificação metodológica candidata; ainda não é um rotulador aprovado nem validado empiricamente.  
**Mercado-alvo:** WIN, condicionado a releases B3 com semântica e cronologia verificadas.  
**Versão:** 1.0.0

## 1. Objetivo e separação temporal

Para cada instante de decisão t:

- **Preditores X(t):** somente observações conhecidas até t, incluindo timestamps de recepção, revisões conhecidas, calendário e proveniência disponíveis naquele instante.
- **Rótulo Y(t,H):** resultado observado estritamente depois de t, em horizonte H, usado exclusivamente como alvo retrospectivo.
- **Previsão:** estimativa produzida em t, sem acesso ao intervalo futuro usado para gerar o rótulo.

Nenhum campo futuro pode entrar no Feature Registry, normalizador, seleção de features ou estado de entrada. O futuro é permitido exclusivamente no construtor de rótulos e na avaliação.

## 2. Unidade de decisão e horizonte

A unidade primária é um snapshot causal com timestamp de decisão UTC, identidade do instrumento/contrato, sessão, calendário, versão do dataset e proveniência.

O horizonte é parametrizado:
- H: duração futura em tempo de relógio; ou
- N: quantidade futura de negócios válidos.

Não misturar os dois tipos no mesmo experimento. Cada configuração declara tipo e valor do horizonte, regras de sessão e tratamento de encerramento/pausa. Por padrão, o horizonte não atravessa sessões. Se o futuro necessário estiver incompleto, o rótulo será indisponível, nunca imputado.

V1 não fixa H, N, bandas ou limiares universais. Os parâmetros serão registrados e congelados antes de cada experimento. A escolha só pode ocorrer no conjunto de treino/validação temporal, nunca pelo desempenho no teste final.

## 3. Referência direcional e escala

A direção de referência d(t) ∈ {-1,+1} deve ser estimada exclusivamente com dados anteriores ou iguais a t, por regra causal versionada. Se não houver direção identificável, o exemplo recebe motivo explícito de ausência de referência.

A escala de movimento s(t)>0 também deve ser calculada somente com passado disponível em t, por estimador versionado de volatilidade/variação ou escala de preço. Método, janela, unidade, warm-up e política de dados ausentes devem constar da configuração. É vedado usar volatilidade calculada incluindo o horizonte futuro.

Para preço futuro P(t,u), define-se deslocamento normalizado:

z(t,u) = d(t) × [P(t,u) − P(t)] / s(t).

O caminho futuro é observado em (t,t+H] ou nos próximos N negócios, conforme a configuração. As estatísticas devem declarar se usam preço de negócio, midpoint ou outra base suportada pela fonte; não misturar bases.

## 4. Estados: definições operacionais candidatas

Os estados são hipóteses de rotulagem, não entidades físicas nem verdades diretamente observáveis. A classificação combina critérios futuros predefinidos, limiares versionados e uma classe explícita de ambiguidade.

### 4.1 Continuidade

O movimento futuro mantém a direção de referência, apresenta deslocamento normalizado positivo suficiente e persistência do caminho. A regra deve combinar:
- deslocamento terminal normalizado;
- fração do caminho futuro alinhada a d(t);
- ausência de violação da regra de invalidação.

Persistência e deslocamento são dimensões distintas. Não declarar continuidade apenas porque o último preço ficou acima/abaixo do preço inicial.

### 4.2 Desaceleração

A direção de referência permanece sem reversão confirmada, mas a intensidade de deslocamento ou velocidade diminui relativamente a uma referência passada comparável. A comparação deve normalizar diferenças de escala e duração. Desaceleração não equivale a absorção, exaustão ou reversão.

### 4.3 Absorção

Exige fluxo agressor válido em sentido definido pela fonte, em magnitude relevante, acompanhado de resposta limitada do preço na direção do fluxo. O rótulo requer:
- cobertura mínima de agressão definida antes do teste;
- método de classificação homogêneo e documentado;
- desequilíbrio agressor futuro acima de limiar configurado;
- deslocamento/eficiência de preço limitado em escala passada;
- janela de fluxo e janela de preço temporalmente comparáveis ou diferença explicitamente controlada.

Sem classificação agressora confiável, o rótulo é indisponível por fluxo, não absorção. Volume alto isolado não prova absorção.

### 4.4 Exaustão

Exige impulso direcional anterior identificável e evidência futura de perda de capacidade de continuidade, sem exigir reversão confirmada. Deve combinar:
- impulso anterior medido até t;
- redução futura de persistência/eficiência ou incapacidade de renovar deslocamento;
- critério separado de reversão.

A ausência de novos extremos, isoladamente, não prova exaustão.

### 4.5 Transição

Indica alteração mensurável na configuração entre subintervalos futuros, por mudança em atributos previamente definidos (direção, volatilidade, eficiência, fluxo ou dispersão). O detector e a distância entre distribuições devem ser definidos antes do teste. Transição é mudança de configuração; não implica direção oposta nem reversão.

### 4.6 Reversão

Exige deslocamento futuro sustentado em direção oposta à referência d(t), com magnitude e persistência mínimas, além de confirmação predefinida. Uma excursão contrária intrahorizonte que não persiste é movimento adverso, não reversão.

## 5. Sobreposição e ambiguidade

Os conceitos não são mutuamente exclusivos por natureza. Uma sequência pode desacelerar, apresentar absorção e depois reverter. Forçar uma única classe perde informação e introduz hierarquia arbitrária.

V1 preservará:
1. Rótulos binários independentes por estado, quando os critérios forem satisfeitos;
2. Rótulo primário derivado somente se uma regra de precedência for aprovada e congelada;
3. AMBIGUOUS quando critérios concorrentes ou evidência insuficiente impedirem classe confiável;
4. UNAVAILABLE quando faltarem dados, cobertura, escala, direção de referência ou completude do horizonte.

Uma regra de apresentação pode priorizar reversão sobre continuidade, mas não apaga rótulos secundários nem altera os alvos originais. A precedência será versionada.

## 6. Invalidação, censura e revisões

Cada classe terá condições de invalidação e confirmação explícitas. Se o horizonte terminar antes da confirmação, o exemplo não será promovido a classe confirmada. Encerramento de sessão, suspensão, falha de feed, ausência de negócios ou janela incompleta geram censura/indisponibilidade conforme política registrada.

Correções e cancelamentos conhecidos após t não podem reescrever o que o modelo poderia saber em t. O replay de rótulos pode usar versão reconciliada posterior para representar o resultado final, mas deve manter separado o conjunto de informação disponível ao preditor em t. A política de revisão usada para o alvo deve ser documentada.

## 7. Prevenção de leakage e sobreposição

- Timestamps de features e knowledge_time devem ser ≤ t.
- O rótulo só consulta eventos no intervalo futuro especificado, com regra de revisão declarada.
- Registrar início/fim do rótulo, tipo/valor do horizonte, versão e motivo de indisponibilidade.
- Treino/teste em ordem cronológica.
- Se janelas de rótulo se sobrepuserem entre folds, aplicar purging e embargo compatíveis com o maior horizonte efetivo.
- Normalizadores e seleção de features são ajustados somente no treino.
- Não selecionar limiares pelo teste final; reservar OOS intocado.
- Exemplos censurados ou ambíguos não viram classe negativa silenciosamente.

## 8. Parâmetros obrigatórios por experimento

Registrar em artefato imutável:
- versão do protocolo e do código;
- instrumento, contrato, sessão e versão do dataset;
- tipo e valor do horizonte;
- regra/janela da direção de referência;
- método/janela da escala s(t);
- preço usado para medir o caminho;
- limiares de deslocamento, persistência, fluxo, resposta de preço e confirmação;
- cobertura mínima de agressão;
- regras de sessão, censura, invalidação e precedência;
- política de correções/cancelamentos;
- sementes, ambiente e hash do conjunto de rótulos.

Nenhum valor default numérico será tratado como recomendação de mercado. A configuração inicial será um espaço de experimentos pré-registrado, não parâmetros escolhidos retrospectivamente.

## 9. Métricas e comparação

Avaliar cada estado como problema binário e, se aprovada, a classe primária como multiclasse. Reportar prevalência, cobertura, matriz de confusão, precisão, recall, Brier Score, Log Loss, ECE e curvas de confiabilidade. Incluir intervalos de incerteza e análise por sessão/regime.

Comparar pelo menos:
- baseline de prevalência/climatologia;
- baseline linear ou logístico com as mesmas features;
- baseline clássico não linear, se justificado;
- QMSI quantum-inspired somente depois de congelados rótulos, horizonte e protocolo.

Comparações usam os mesmos exemplos, splits e informação. Avaliação financeira é posterior e inclui custos, slippage, liquidez e regras de execução. Qualidade de rótulo ou previsão não demonstra rentabilidade.

## 10. Hipóteses e gates

A especificação habilita, mas não confirma, H4, H6 e H7. H4 exige validação específica do rótulo de absorção com fluxo confiável. H6 compara probabilidades com baselines sob o mesmo alvo. H7 exige walk-forward e períodos/regimes não vistos.

**Gate metodológico:** critérios operacionalmente inequívocos, configuração versionada, testes de cronologia/censura/leakage e revisão metodológica.

**Gate empírico:** prevalência e qualidade dos rótulos auditadas em dados reais, robustez dos limiares, desempenho OOS calibrado e comparação com baselines.

**Estado atual:** especificação candidata. Não há rótulos WIN reais, prevalências medidas, limiares aprovados, previsões calibradas ou vantagem estatística demonstrada.
