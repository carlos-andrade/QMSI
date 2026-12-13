# Dependência entre Features Registradas — V1

**Estado:** anotação registry-aware implementada; associação empírica real WIN pendente.

## Objetivo

O módulo `channel_dependence_registry.py` conecta o cálculo descritivo Pearson/Spearman ao `FeatureRegistry`. Cada par passa a carregar:
- IDs/colunas das duas features;
- canais P/F/V/L/R;
- tipo de janela declarado;
- indicação de mesmo canal;
- indicação de mesmo tipo de janela;
- tamanho amostral pareado, cobertura e coeficientes.

## Interpretação rigorosa

`same_window_kind=True` significa apenas que ambas as features declaram a mesma classe (`TRADE_COUNT`, `CLOCK_TIME` ou `SESSION_CUMULATIVE`). **Não** prova que usam o mesmo tamanho de janela, os mesmos eventos, ou exposição temporal equivalente. O tamanho N, duração Δ, fronteiras exatas e timestamps efetivamente consumidos continuam a ser necessários para comparabilidade forte.

Pearson mede associação linear; Spearman mede associação monotônica por ranks. Ambos são descritivos. A implementação não calcula p-values porque observações intradiárias são serialmente dependentes e as janelas podem sobrepor-se. Não há causalidade, importância preditiva ou regra automática de exclusão.

## Uso e limitações

A função opera somente sobre colunas presentes no frame e definidas no registry. Exige timestamps de decisão UTC únicos e crescentes, validação herdada do cálculo pareado, e reporta missingness via cobertura pareada. Pares com poucos dados ou feature constante retornam correlações nulas com status explícito.

Próximas análises em dados reais:
1. estimar distribuição temporal das correlações por sessão e regime;
2. usar blocos temporais/bootstrap apropriado para dependência serial, com desenho pré-especificado;
3. comparar contribuição incremental por ablação walk-forward;
4. avaliar estabilidade dos resultados em diferentes contratos e períodos.

A correlação não deve ser usada isoladamente para reduzir a dimensão do estado QMSI.
