# QMSI — Canal P (Price) V1

**Status:** features descritivas implementadas; interface estrita com escopo de calendário disponível; metodologia de score e integração com amplitudes não aprovadas.

## 1. Objetivo

Extrair evidências exclusivamente do caminho de preços dos negócios individuais, sem utilizar volume agressor, VWAP, volatilidade externa ou informação futura. O cálculo de features permanece compatível com janelas em quantidade de negócios. A seleção de janelas agora oferece variantes explícitas por quantidade de negócios e por tempo de relógio; a metodologia comparativa está em `docs/CHANNEL_P_WINDOW_METHODOLOGY_V1.md`.

## 2. Entradas e escopo

A interface de compatibilidade `calculate_price_features` recebe TickEvent, session_id e window_size; o session_id é informado pelo chamador e não é autenticado por essa função. Para processamento com atribuição verificável, usar `scope_tick_events` com calendário versionado e depois `calculate_scoped_price_features`. Essa interface estrita rejeita eventos sem sessão, janelas que misturam sessões ou versões de calendário e empates de timestamp sem sequence_number nos dois eventos adjacentes. A atribuição é metadado derivado e não modifica o TickEvent bruto.

Não agrega contratos diferentes. Não mistura sessões. Não ordena silenciosamente os eventos. Quando timestamps coincidem e ambos os sequence_number existem, exige sequência crescente. Empates sem sequência são contabilizados como incerteza de ordenação intratimestamp.

## 3. Features implementadas

Para preços p_1,...,p_N positivos:

- Deslocamento líquido: D = p_N - p_1.
- Caminho absoluto: L = soma(i=2..N) |p_i - p_(i-1)|.
- Eficiência assinada: E_s = D/L, quando L > 0; caso contrário 0.
- Eficiência direcional: E_d = |E_s|, limitada a [0,1].
- Retorno logarítmico acumulado: R = ln(p_N/p_1).
- Variação realizada em tempo de eventos: RV = soma(i=2..N) [ln(p_i/p_(i-1))]^2.
- Contagem de variações de preço nulas entre negócios consecutivos.

Se L=0, D=0 e as eficiências são reportadas como zero, mas path_length permanece zero para distinguir ausência de deslocamento de uma trajetória com movimento e retorno ao ponto inicial. Zero não representa previsão neutra.

## 4. Limites de interpretação

1. E_d mede quão linear foi o caminho observado, não força compradora/vendedora.
2. O sinal de D e R descreve deslocamento passado na janela, não prevê o próximo movimento.
3. RV não é volatilidade anualizada nem estimativa calibrada de risco; é soma de retornos quadráticos em tempo de negócios.
4. Negócios repetidos no mesmo preço são preservados. Não são deduplicados.
5. O canal P não identifica agressor, absorção, liquidez disponível ou preço executável.
6. A janela em N negócios não tem duração constante; qualquer comparação deverá considerar a duração efetiva e o horário da sessão.
7. A janela por tempo usa o intervalo (t-Δ, t], exige janela completa desde a abertura da sessão e quantidade mínima de negócios configurada.
8. Os seletores rejeitam eventos CORRECTION/CANCEL até existir reconciliação explícita desses eventos.
9. O comparador pareado avalia ambas as janelas no mesmo timestamp de decisão; uma variante indisponível registra motivo específico, enquanto dados estruturalmente inválidos continuam gerando erro.
10. Não há normalização estatística, score direcional, peso de canal ou conversão em amplitude complexa nesta entrega.

## 5. Ausências e qualidade

O contrato TickEvent já exige preço e quantidade positivos e timestamp com timezone. O canal exige pelo menos dois eventos e session_id não vazio. Na interface de compatibilidade, falta de sequência nos timestamps empatados é exposta em timestamp_ties_without_sequence. Na interface estrita, esses empates são rejeitados por ambiguidade; nenhuma sequência é inventada.

## 6. Testes

A suíte inclui tests/test_channel_p.py, tests/test_scoped_channel_p.py, tests/test_channel_p_properties.py e tests/test_channel_p_windows.py. Os seletores de janela possuem testes sintéticos para fronteiras temporais, aquecimento, limites de sessão, ordenação e eventos de correção/cancelamento. A execução GitHub Actions 49038931943, commit 2d4719ab7f45047a3caeab76443c44be8927beee, aprovou 79 testes em 0,58 s. Inclui comparação pareada, registro de janelas indisponíveis, avaliação descritiva por sessão e verificação de distribuições de features.

Os testes usam eventos sintéticos e verificam a implementação. Não demonstram que P acrescenta poder preditivo ou rentabilidade no WIN.

## 7. Janelas e seleção temporal

A seleção de janelas foi separada do cálculo de features. `select_trade_count_window` seleciona os últimos N negócios da sessão/contrato corrente. `select_clock_time_window` seleciona eventos em (t-Δ, t], exigindo que a janela completa caiba na sessão e que haja pelo menos `min_events`. Ambos retornam metadados de exposição e não calculam scores. O tempo de atividade permanece não implementado.

## 8. Comparação pareada

`compare_price_windows` avalia as variantes TRADE_COUNT e CLOCK_TIME no mesmo evento final de decisão e devolve, para cada uma, seleção, features P ou motivo de indisponibilidade. Uma janela que ainda não completou o aquecimento não invalida a outra variante. Erros estruturais — como ordem temporal inválida ou ausência de escopo — não são mascarados como simples indisponibilidade.

O comparador opera em um instante de decisão por chamada. Ainda não é um avaliador de sessão completo nem calcula cobertura agregada de um dataset. A avaliação longitudinal deverá iterar por decisões de forma eficiente, respeitando a dependência entre janelas sobrepostas.

## 9. Próximas decisões metodológicas

Antes de converter as features em evidência normalizada para amplitudes, definir e testar: (a) escalas robustas condicionadas por horário/sessão; (b) janela fixa em negócios versus janelas de relógio como variantes; (c) tratamento de microestrutura e mudanças mínimas de preço; (d) redundância entre R, D, E_d e o futuro canal R (Risk); e (e) contribuição incremental contra baseline clássico sem interferência.


### Proveniência e integridade do fluxo — aditivo 2026-12-13

`PriceFeatures` agora inclui `source_id`. O cálculo rejeita mistura de fontes dentro da janela e eventos diferentes de `TRADE`; o caminho estrito `calculate_scoped_price_features` exige `CONTINUOUS` e `segment_id` em todos os eventos selecionados. `calculate_price_features` permanece como interface de compatibilidade para eventos não calendarizados, mas também exige sequência de uma única fonte e apenas negócios executados.
