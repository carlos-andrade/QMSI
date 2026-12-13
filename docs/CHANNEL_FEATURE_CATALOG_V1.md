# Catálogo de Features dos Canais — V1

**Estado:** catálogo candidato implementado; sem validação empírica.  
**Versão:** `qmsi-channel-features-v1`

## Objetivo e origem

O catálogo deriva dos campos numéricos das dataclasses atuais `PriceFeatures`, `FlowFeatures`, `VolumeFeatures`, `LocationFeatures` e `RiskFeatures`, achatados por `SynchronizedSnapshot.to_feature_row()` como `<canal>.<campo>`.

Não cria medições novas, não altera os extratores e não afirma que qualquer campo prevê estados futuros.

## Inventário

| Canal | Campos candidatos | Janela |
|---|---|---|
| P | `net_displacement`, `path_length`, `signed_efficiency`, `directional_efficiency`, `log_return`, `realized_variation`, `zero_change_count` | TRADE_COUNT |
| F | `buy_quantity`, `sell_quantity`, `unknown_quantity`, `signed_quantity`, `signed_imbalance_classified`, `aggressor_coverage`, `unknown_quantity_share` | TRADE_COUNT |
| V | `total_quantity`, `mean_trade_quantity`, `median_trade_quantity`, `max_trade_quantity`, `largest_trade_share`, `quantity_hhi` | TRADE_COUNT |
| L | `distance_from_vwap`, `relative_distance_ratio` | SESSION_CUMULATIVE |
| R | `downside_semivariance`, `upside_semivariance`, `downside_share`, `maximum_drawdown`, `maximum_absolute_log_return` | CLOCK_TIME |

Os nomes de origem completos e as unidades estão definidos no código em `src/qmsi/validation/feature_catalog.py`.

## Semântica e exclusões

- Quantidades F/V usam a unidade de quantidade declarada pela fonte; não são tratadas como turnover financeiro.
- Distâncias de P/L são pontos de preço; retornos, razões e semivariâncias são adimensionais nas unidades indicadas.
- `L.location` (`ABOVE/BELOW/AT`) e `F.aggressor_methods` são categóricos/metadados e não entram no transformer numérico.
- Identidade, timestamps, contagens de eventos e parâmetros são metadados, não features preditoras neste catálogo.
- Preço absoluto e VWAP absoluto não são incluídos como níveis crus; foram priorizadas distâncias e razões.
- F e V compartilham informação de quantidade; P e R compartilham preços/retornos; L reutiliza preço e quantidade acumulada. A redundância e contribuição incremental precisam ser medidas em dados reais.

## Janelas e comparabilidade

P/F/V usam janelas por contagem de negócios; R usa janela de tempo de relógio; L acumula desde a abertura da sessão. Uma linha sincronizada representa o mesmo instante de decisão, mas não a mesma exposição temporal ou o mesmo número de eventos. O modelo deve preservar essa distinção.

Valores ausentes, como `F.signed_imbalance_classified` sem quantidade classificada e `R.downside_share` sem variação total, permanecem ausentes. O transformer gera máscara explícita; ausência não significa zero.

## Transformação e gates

O registro é produzido por `default_channel_feature_registry()`. A transformação robusta usa mediana/IQR ajustados exclusivamente no treino de cada fold. IQR zero gera erro explícito, sem escala artificial.

Antes de modelar:
1. medir cobertura e missingness por feature, sessão e regime;
2. medir dependência e redundância em dados reais;
3. realizar ablação por feature/canal;
4. comparar baselines com as mesmas entradas e cortes temporais;
5. fixar rótulos e horizonte antes da avaliação preditiva.

## Limitações

A unidade econômica da quantidade depende do contrato da fonte. O release real B3 ainda não está conectado e validado no QMSI. Testes automatizados verificam nomes e janelas do contrato de software; não validam a qualidade do fluxo WIN, a equivalência com Profit ou a utilidade preditiva.
