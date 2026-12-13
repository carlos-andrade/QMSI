# QMSI — Auditoria integrada dos canais P, F, V, L e R — V1

**Data:** 2026-12-13  
**Escopo:** revisão estática dos extratores e protocolos versionados.  
**Estado:** auditoria estrutural concluída; correção de comparabilidade do canal F publicada; validação empírica WIN pendente.  
**Fontes:** `src/qmsi/channels/channel_p.py`, `channel_f.py`, `channel_v.py`, `channel_l.py`, `channel_r.py`, `windows.py`, `validation/channel_dependence.py`, testes correspondentes e `docs/CHANNEL_DEPENDENCE_PROTOCOL_V1.md`.

## 1. Conclusão executiva

Os cinco canais possuem responsabilidades descritivas distintas, mas **não são cinco fontes independentes de informação**. Há insumos partilhados e janelas temporais não equivalentes. Nenhum canal está aprovado como amplitude complexa ou como probabilidade futura.

A auditoria não encontrou base para declarar redundância empírica ou contribuição incremental sem dados reais WIN. As conclusões abaixo são estruturais e matemáticas, não resultados estatísticos de mercado.

## 2. Matriz de auditoria

| Canal | Medição atual | Janela | Dependências principais | Estado |
|---|---|---|---|---|
| P — Price | deslocamento, caminho, eficiência, retorno log e variação realizada | últimos N negócios | trajetória de preços | descritivo; sem amplitude |
| F — Flow | quantidades BUY/SELL/UNKNOWN, imbalance classificado e cobertura | últimos N negócios | quantidade e classificação de agressor da fonte | descritivo; metodologia única exigida por janela |
| V — Volume | quantidade total, média, mediana, máximo, participação máxima e HHI | últimos N negócios | quantidade por negócio, partilhada com F | descritivo; não mede volume financeiro |
| L — Location | VWAP cumulativa da sessão e distância relativa do último preço | desde a abertura da sessão | preço e quantidade; acumulação dependente da completude do fluxo | descritivo; completude é atestada pelo chamador |
| R — Risk | semivariâncias, semidevios, downside share, drawdown e maior retorno absoluto | janela de relógio (t-Δ,t] | trajetória de preços, partilhada com P | descritivo; exposição temporal distinta de P |

## 3. Achados por canal

### 3.1 P — Price

- O extrator estrito usa eventos calendar-scoped, exige segmento CONTINUOUS, sessão e versão de calendário consistentes.
- A janela por negócios e a janela por relógio possuem seletores separados e comparação pareada documentada.
- A variação realizada é a soma dos retornos logarítmicos quadráticos na janela selecionada; não é volatilidade anualizada.
- A interface de compatibilidade `calculate_price_features` não oferece as mesmas garantias de escopo que `calculate_scoped_price_features`; produção deve preferir a interface estrita.
- P e R não devem ser comparados como se tivessem a mesma exposição. A identidade entre RV e soma das semivariâncias só se aplica à mesma sequência exata de retornos e ao mesmo denominador.

**Decisão:** manter P como extrator descritivo; não aprovar amplitude.

### 3.2 F — Flow

- Somente BUY/SELL documentados pela fonte entram no fluxo assinado; UNKNOWN permanece no total e na cobertura.
- `signed_imbalance_classified` é indefinido (`None`) quando não há quantidade classificada. Isso é correto e não deve ser substituído por zero.
- A cobertura é quantidade classificada / quantidade total; não é uma medida de acurácia da classificação.
- **Problema identificado e corrigido nesta auditoria:** a implementação somava BUY/SELL de diferentes `aggressor_method` dentro da mesma janela, embora as metodologias possam ter semânticas distintas. O resultado era um imbalance numericamente calculável, mas potencialmente sem significado homogêneo.
- A implementação agora rejeita janelas com mais de um método de classificação entre eventos BUY/SELL. UNKNOWN não contribui método. A suíte foi alterada para exigir essa rejeição.

**Decisão:** F continua dependente de metodologia documentada e cobertura suficiente. O método deve ser parte da proveniência do snapshot.

### 3.3 V — Volume

- Mede quantidade contratual e distribuição dos tamanhos de negócio; não calcula volume financeiro.
- HHI é a soma dos quadrados das participações de quantidade por negócio e está entre 1/N e 1 para N quantidades positivas.
- `largest_trade_share` e `quantity_hhi` são estatísticas da mesma distribuição e não devem ser contadas como evidências independentes sem teste incremental.
- `trade_count` é constante quando a janela é fixada em N negócios; não é feature útil para discriminar observações nesse desenho.

**Decisão:** manter V como descrição da distribuição de tamanho; evitar duplicação de features altamente relacionadas.

### 3.4 L — Location

- Calcula VWAP da sessão por soma(preço × quantidade) / soma(quantidade), apenas com negócios CONTINUOUS; eventos AUCTION são explicitamente excluídos.
- A janela é cumulativa desde a abertura, não equivalente à janela recente de P/F/V/R.
- `session_stream_complete=True` é uma atestação do chamador. A função verifica consistência estrutural, mas não consegue provar que o feed contém todos os negócios desde a abertura.
- `first_observed_timestamp` é exposto para auditoria; não se deve confundi-lo com a abertura da sessão.
- Sem prova externa de completude, L pode produzir uma VWAP matematicamente correta sobre um subconjunto incompleto e ainda assim incorreta como VWAP integral da sessão.

**Decisão:** manter o gate de completude. O futuro adaptador deverá fornecer evidência de continuidade/sequence e reconciliação de contagens ou outro mecanismo verificável; uma flag booleana isolada não é prova de completude.

### 3.5 R — Risk

- Usa janela de relógio (t-Δ,t], com aquecimento completo do segmento e mínimo de eventos.
- Semivariâncias usam todos os retornos observados como denominador, não apenas os retornos negativos ou positivos.
- `downside_share` é indefinido quando a trajetória é plana; `None` é correto.
- Drawdown é o maior declínio percentual desde o pico corrente dentro da janela, não drawdown da sessão nem perda futura.
- `maximum_absolute_log_return` é o maior movimento entre negócios consecutivos dentro da janela.

**Decisão:** manter R como medição descritiva de assimetria/risco de trajetória. Não o interpretar como previsão de perda.

## 4. Dependências e redundâncias conhecidas

1. **F ↔ V:** ambos consomem quantidade por negócio. F separa agressor; V mede distribuição de tamanho. A quantidade total é compartilhada e não constitui confirmação independente.
2. **P ↔ R:** ambos consomem preços e retornos. R usa janela de relógio; P usa janela por negócios. Comparações algébricas exigem exatamente os mesmos retornos.
3. **V interno:** HHI e maior participação derivam da mesma distribuição de quantidades; podem ser fortemente relacionados.
4. **P ↔ L:** P mede trajetória recente; L mede localização relativa a VWAP acumulada desde a abertura. A relação deve ser avaliada por horário e regime.
5. **L:** sua informação depende de completude do fluxo cumulativo, que não é provada pelo extrator.

Correlação, mesmo baixa ou alta, não determina redundância preditiva nem causalidade. A contribuição incremental requer ablação fora da amostra.

## 5. Comparabilidade temporal — bloqueio para amplitudes

As janelas atuais não são homogêneas:

- P/F/V: últimos N negócios;
- R: duração fixa de relógio;
- L: acumulado desde a abertura.

O timestamp final comum não equaliza a exposição observada. Antes de converter features em amplitudes, o snapshot sincronizado deverá carregar, por canal:

- instante de decisão UTC;
- último evento consumido e timestamp de ocorrência;
- timestamp de recepção, quando disponível, para simulação sem look-ahead;
- fonte, contrato, sessão, versão do calendário e segmento;
- tipo e extensão da janela;
- quantidade de eventos e cobertura;
- método de agressor e cobertura classificada, quando aplicável;
- status explícito de disponibilidade e motivo de ausência.

Nenhuma feature ausente poderá ser substituída por zero. Transformadores e normalizadores deverão ser ajustados exclusivamente no treino de cada fold temporal.

## 6. Correção publicada

O canal F passou a rejeitar uma janela que combine mais de um método de classificação BUY/SELL. Isso impede agregar classificações potencialmente não comparáveis em um único signed imbalance.

Arquivos:
- `src/qmsi/channels/channel_f.py`
- `tests/test_channel_f.py`

Commits:
- implementação: `4fb9151249211719f5608d80d2c1ff978d20d184`
- teste: `a2a3a117dddc5517f67070a5a88eb5fd1f1c1e5b`

A alteração é uma correção de semântica de medição; não é evidência de melhoria preditiva.

## 7. Decisões e próximos gates

### Aprovado
- manter os cinco extratores descritivos;
- preservar as janelas atuais como variantes distintas, com metadados explícitos;
- rejeitar mistura de métodos de agressor na janela F;
- manter UNKNOWN e features indefinidas como valores ausentes semanticamente explícitos;
- não tratar F/V, P/R ou P/L como evidências independentes por definição.

### Pendente
1. Definir o contrato de snapshot sincronizado e validar causalidade por timestamp de ocorrência e recepção.
2. Definir política verificável de completude para VWAP L.
3. Formalizar a unidade de decisão e a cadência comum sem destruir a semântica das janelas.
4. Construir matriz de dependência com dados reais WIN e intervalos robustos à dependência serial.
5. Executar ablação temporal e comparar cada canal com baselines clássicos.
6. Só depois especificar amplitudes e fases; a escolha não pode ser inferida apenas da matriz de correlação.

## 8. Limitações

Esta é uma auditoria estática do código e dos testes sintéticos versionados. Não houve ingestão de dados reais WIN, avaliação de cobertura de feed, cálculo de correlações de mercado, teste de previsão, backtest ou demonstração de vantagem estatística.

**Conclusão:** a arquitetura dos canais é aproveitável, mas ainda não existe evidência para somá-los como cinco confirmações independentes nem para convertê-los em amplitudes complexas definitivas.
