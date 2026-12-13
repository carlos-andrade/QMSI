# Canal R (Risk) — V1 provisória

**Estado:** implementação descritiva inicial; sem score, previsão ou validação empírica.  
**Mercado-alvo:** WIN — Mini-Índice B3.  
**Código:** `src/qmsi/channels/channel_r.py`  
**Testes:** `tests/test_channel_r.py`

## 1. Objetivo

O Canal R descreve assimetria de retornos e perda máxima observada dentro de uma janela intradiária de tempo de relógio. A intenção é caracterizar risco de trajetória, e não repetir a variação realizada do Canal P.

A interface pública é:

```python
calculate_scoped_risk_features(
    events,
    duration=timedelta(...),
    min_events=2,
)
```

Não existe duração padrão deliberada: o chamador precisa definir o horizonte. Nenhuma janela foi escolhida como ótima ou validada para WIN.

## 2. Seleção da janela

A função reutiliza `select_clock_time_window` e opera sobre:

\[
(t-\Delta t,\ t]
\]

O instante corrente é incluído; o limite esquerdo é exclusivo. O seletor verifica se o horizonte solicitado cabe temporalmente desde a abertura do segmento contínuo mais recente e exige o número mínimo de negócios. Isso é um controle de warm-up, não uma prova de que o feed não possui lacunas: a função não consegue detectar negócios omitidos na origem. A função não atravessa segmentos, leilões, pausas, sessões, calendários, símbolos ou contratos. Correções e cancelamentos são rejeitados até reconciliação. Timestamps iguais exigem sequência estritamente crescente.

O Canal R também rejeita mistura de `source_id` dentro da janela selecionada.

## 3. Definições matemáticas

Para preços positivos observados em ordem cronológica (p_0,\ldots,p_n), os retornos logarítmicos são:

\[
r_i=\ln\left(\frac{p_i}{p_{i-1}}\right),\quad i=1,\ldots,n
\]

As semivariâncias são momentos parciais de segunda ordem com limiar zero, divididos pelo número total de retornos:

\[
SV^- = \frac{1}{n}\sum_{i=1}^{n}\min(r_i,0)^2
\qquad
SV^+ = \frac{1}{n}\sum_{i=1}^{n}\max(r_i,0)^2
\]

As semideviações são as raízes quadradas:

\[
SD^- = \sqrt{SV^-},\qquad SD^+ = \sqrt{SV^+}
\]

A participação negativa na semivariância total é:

\[
S^- = \frac{SV^-}{SV^-+SV^+}
\]

Se ambos os lados forem zero, (S^-) é `None`, pois a razão é indefinida. O denominador das semivariâncias é sempre o total de retornos, não apenas a quantidade de retornos negativos ou positivos.

O drawdown máximo intrajanela usa o pico móvel observado dentro da própria janela:

\[
MDD = \max_i\left(\frac{H_i-p_i}{H_i}\right),
\qquad H_i=\max_{0\leq j\leq i}p_j
\]

Também é reportado o maior módulo de retorno logarítmico individual:

\[
R_{max}=\max_i |r_i|
\]

## 4. Campos de saída

- `downside_semivariance`, `upside_semivariance`: semivariâncias negativas e positivas.
- `downside_semideviation`, `upside_semideviation`: raízes quadradas das semivariâncias.
- `downside_share`: participação negativa; indefinida (`None`) em trajetória sem variação.
- `maximum_drawdown`: drawdown máximo do pico ao vale dentro da janela.
- `maximum_absolute_log_return`: maior movimento absoluto entre dois negócios adjacentes.
- Identidade do ativo, contrato, fonte, sessão e versão do calendário, timestamps, duração pedida e contagem de negócios/retornos.

Os valores são descrições históricas até o negócio corrente. Não são estimativas de perda futura, VaR, Expected Shortfall, volatilidade condicional ou risco de posição.

## 5. Relação com os outros canais

- **P:** já calcula variação realizada como soma dos retornos logarítmicos ao quadrado. Matematicamente, (SV^-+SV^+) é a variação realizada dividida por (n), na mesma sequência de retornos. Portanto, as duas semivariâncias não são informação independente da variação realizada; sua contribuição potencial é a decomposição de assimetria entre movimentos negativos e positivos.
- **R — drawdown:** preserva ordem e dependência de trajetória. Pode diferenciar caminhos com retornos agregados semelhantes, mas isso precisa ser medido.
- **V:** descreve quantidade e concentração por negócio. R não usa quantidade para ponderar retornos.
- **F:** descreve agressor apenas quando classificado pela fonte. R não infere fluxo.
- **L:** descreve localização em relação à VWAP cumulativa da sessão. R não usa VWAP.

Correlação e redundância entre canais deverão ser quantificadas na futura análise de ablação; não se presume contribuição incremental.

## 6. Limitações e riscos metodológicos

1. A janela por tempo de relógio foi escolhida para explicitar o horizonte de risco; sua duração é parâmetro obrigatório, ainda não calibrado.
2. O seletor verifica warm-up temporal e mínimo de eventos, mas não prova completude do fluxo. O chamador precisa garantir cobertura e reconciliação por meio da aquisição e do manifesto de dados.
3. O drawdown é calculado somente sobre os preços presentes na janela. Não representa drawdown desde a abertura da sessão nem risco de uma posição com preço de entrada externo.
4. Semivariância depende da frequência de observação e da sequência de negócios. Mudanças na granularidade e no feed alteram a amostra.
5. O uso de retornos entre negócios não corrige automaticamente negócios repetidos no mesmo preço, timestamps agrupados ou microestrutura.
6. O canal não pondera por quantidade, agressor, spread ou liquidez.
7. Converter `Decimal` para `float` é feito para logaritmos e estatísticas; a precisão resultante é adequada a estatística descritiva, não a contabilidade de preço.
8. Testes usam eventos sintéticos. Não demonstram qualidade de dados nem eficácia no WIN real.
9. Não há classificação de regime, amplitude, score, previsão ou recomendação operacional.

## 7. Testes e gate

Os testes cobrem semivariância com denominador explícito, trajetória plana, drawdown pico-vale, maior retorno absoluto, limites da janela, warm-up, mínimo de eventos, leilão, correção/cancelamento, timestamps iguais e mistura de fontes.

**Gate pendente:** executar a suíte completa no GitHub Actions e revisar os resultados. Depois, avaliar cobertura e estabilidade em dados reais autorizados, medir redundância com P e testar incremento contra baselines clássicos. Não congelar a semântica global dos canais antes dessas análises.
