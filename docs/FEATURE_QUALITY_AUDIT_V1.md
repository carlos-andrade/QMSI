# Auditoria de Qualidade das Features — V1

**Estado:** auditoria descritiva implementada; sem seleção automática e sem dados reais WIN.  
**Escopo:** cobertura, missingness e distribuição marginal por feature registrada.

## Métricas produzidas

Para cada feature do `FeatureRegistry`, `audit_feature_frame()` retorna:
- total de linhas;
- observações não ausentes e ausentes;
- taxa de missingness;
- número de valores únicos;
- mediana, Q1, Q3 e IQR quando há observações;
- status descritivo: `NO_OBSERVATIONS`, `CONSTANT` ou `VARIABLE`.

Coluna ausente no DataFrame é reportada como 100% ausente. Valores ausentes não são convertidos em zero. Valores booleanos, texto não numérico e infinitos são rejeitados.

## Interpretação

Os status não são decisão automática de inclusão/exclusão. Uma feature constante pode ser constante apenas em determinado recorte; uma taxa alta de missingness pode ser esperada por semântica (por exemplo, imbalance sem quantidade classificada). O contexto por sessão, regime, contrato, fonte e janela deve ser examinado antes de qualquer decisão.

Não há limiares universais embutidos. Limites de cobertura, variabilidade ou missingness devem ser pré-registrados para cada experimento, justificados pela disponibilidade esperada e avaliados apenas com dados conhecidos no instante de decisão.

## Limites

A auditoria marginal não mede:
- dependência serial, estabilidade temporal ou drift;
- redundância multivariada;
- contribuição incremental para previsão;
- qualidade semântica da agressão ou completude do VWAP;
- relação com rótulos futuros;
- valor financeiro líquido.

Essas análises exigem dados reais versionados, desenho experimental e cortes cronológicos. O release B3 permanece a fonte externa de dados; o QMSI não duplica sua aquisição.
