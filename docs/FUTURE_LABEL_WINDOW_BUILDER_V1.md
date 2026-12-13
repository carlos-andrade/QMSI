# Future Label Window Builder V1

## Escopo

O módulo `qmsi.validation.label_windows` implementa apenas a extração causal da janela futura usada na construção de alvos. Ele **não classifica** continuidade, desaceleração, absorção, exaustão, transição ou reversão. Isso evita introduzir limiares e precedências ainda não aprovados.

## Contrato

- `LabelHorizon(CLOCK_TIME, seconds)`: extrai eventos em (t, t+H]. Exige `session_coverage[session_id]` atestando cobertura até t+H; sem essa evidência, retorna `CENSORED_COVERAGE`.
- `LabelHorizon(TRADE_COUNT, N)`: extrai os próximos N eventos da mesma sessão. Se a sequência disponível for insuficiente, retorna `NO_FUTURE_EVENTS`; se houver mudança de sessão antes de N eventos, retorna `CENSORED_SESSION`.
- Evento com timestamp exatamente igual a t é excluído.
- Eventos devem estar ordenados por timestamp UTC; preços devem ser numéricos e finitos.
- Não atravessa sessões silenciosamente.

## Limites

A atestação de cobertura é fornecida pelo chamador e não é validada contra a fonte. O módulo não prova completude do feed, semântica de correções/cancelamentos, identidade do contrato ou validade da sessão. Esses pontos dependem do adaptador B3 e dos contratos de dados publicados. A janela futura é alvo retrospectivo e nunca pode ser incorporada às features em t.

## Validação

Testes sintéticos cobrem exclusão do instante de decisão, horizontes por tempo/contagem, cobertura ausente, fronteira de sessão, ordenação e configuração inválida. Não são evidência de compatibilidade com WIN real.
