# QMSI — Canal P (Price) V1

**Status:** implementação inicial de features descritivas; metodologia de score e integração com amplitudes não aprovadas.

## 1. Objetivo

Extrair evidências exclusivamente do caminho de preços dos negócios individuais, sem utilizar volume agressor, VWAP, volatilidade externa ou informação futura. A unidade da janela é quantidade de negócios, não tempo de relógio.

## 2. Entradas e escopo

A função recebe uma sequência cronológica de TickEvent, um session_id explícito e window_size. A janela utilizada são os últimos N eventos, incluindo o evento mais recente. O chamador deve entregar eventos de uma única sessão; a função valida símbolo, contrato e ordem temporal, mas não consulta calendário nem atribui sessão.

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
7. Não há normalização estatística, score direcional, peso de canal ou conversão em amplitude complexa nesta entrega.

## 5. Ausências e qualidade

O contrato TickEvent já exige preço e quantidade positivos e timestamp com timezone. O canal exige pelo menos dois eventos e session_id não vazio. Falta de sequência nos timestamps empatados é exposta em timestamp_ties_without_sequence; não é corrigida por ordenação inventada.

## 6. Testes

A suíte tests/test_channel_p.py cobre trajetória ascendente e descendente, caminho com preços repetidos, seleção da janela final, mistura de contratos, timestamps fora de ordem, empates temporais, ausência de sequência e parâmetros inválidos.

Os testes usam eventos sintéticos e verificam a implementação. Não demonstram que P acrescenta poder preditivo ou rentabilidade no WIN.

## 7. Próximas decisões metodológicas

Antes de converter as features em evidência normalizada para amplitudes, definir e testar: (a) escalas robustas condicionadas por horário/sessão; (b) janela fixa em negócios versus janelas de relógio como variantes; (c) tratamento de microestrutura e mudanças mínimas de preço; (d) redundância entre R, D, E_d e o futuro canal R (Risk); e (e) contribuição incremental contra baseline clássico sem interferência.
