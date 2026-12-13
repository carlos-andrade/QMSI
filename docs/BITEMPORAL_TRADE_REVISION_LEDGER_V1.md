# Ledger bitemporal de revisões de negócios — V1

## Objetivo

Preservar a visão histórica que o QMSI teria em cada instante de decisão. Uma correção/cancelamento conhecido em (t_k) não pode alterar decisões anteriores a (t_k).

## Contrato implementado

O módulo `qmsi.validation.revision_ledger` recebe:
- negócios originais `TickEvent`, todos com `trade_id` e `receive_timestamp`;
- revisões imutáveis `TradeRevision`, com identificador próprio, negócio-alvo, `knowledge_time`, ação e, para substituição, um `TickEvent` completo;
- timestamp UTC da decisão.

Política semântica desta V1:
- `REPLACE`: substituição integral do negócio anterior;
- `CANCEL`: tombstone que remove o negócio da visão ativa;
- revisões são ordenadas por `knowledge_time`, nunca pelo timestamp do negócio;
- somente revisões com `knowledge_time <= decision_timestamp` são aplicadas;
- negócio original só integra a visão se `receive_timestamp <= decision_timestamp`;
- negócio recebido com `event_timestamp` posterior à decisão é rejeitado;
- substituição exige `receive_timestamp` igual a `knowledge_time` e não pode ter `event_timestamp` posterior à decisão;
- múltiplas substituições sequenciais são permitidas;
- revisão após cancelamento, referências órfãs, IDs duplicados, revisões concorrentes no mesmo instante e identidade incompatível são rejeitados.

## Limite crítico — semântica da fonte

A política `REPLACE` é um contrato canônico do QMSI, não uma afirmação sobre a B3. Um adaptador só pode mapear registros de origem para esta política se a documentação oficial da fonte demonstrar que a correção representa a substituição integral do negócio. Se a fonte usar deltas, encadeamento de versões, timestamps distintos ou regras de precedência, será necessário outro adaptador/política. Não inferir.

`knowledge_time` deve representar o instante confiável em que o processo passou a conhecer a revisão. Não confundir timestamp de publicação da bolsa, timestamp do negócio e timestamp de recepção local. A integridade e a autenticidade desse campo dependem do contrato e da captura de origem.

## Falhas fechadas

O ledger rejeita:
- negócio original sem `trade_id` ou `receive_timestamp`;
- negócio original ainda não recebido na decisão (é omitido da visão, não antecipado);
- negócio recebido com timestamp de evento posterior à decisão;
- substituição sem timestamp de recepção, com recepção divergente de `knowledge_time` ou timestamp de evento futuro;
- revisão órfã ou recebida antes do negócio original;
- duplicidade de identificadores;
- duas revisões para o mesmo negócio no mesmo `knowledge_time`;
- revisão posterior a cancelamento;
- mistura de fonte, símbolo ou contrato;
- substituição que não mantém o ID do negócio-alvo.

A V1 não tenta adivinhar ordem por sequência numérica, não repara feeds, não prova completude e não reconstrói semântica de correções da B3.

## Testes

Os testes são sintéticos e verificam:
- correção tardia não afeta decisão anterior;
- cancelamento só afeta decisões a partir do conhecimento;
- múltiplas substituições em ordem temporal;
- órfãos, IDs duplicados, revisões concorrentes, pós-cancelamento e identidade inválida;
- negócio original ainda não recebido, negócio futuro e substituição com timestamps inconsistentes.

Esses testes validam a lógica do ledger; não validam a compatibilidade com dados reais B3.

## Integração pendente

O replay e o snapshot atuais continuam bloqueando CORRECTION/CANCEL não reconciliados. A integração só deve ocorrer depois de:
1. inspecionar o contrato de publicação B3;
2. documentar a semântica de revisão e o timestamp de conhecimento;
3. construir adaptador de origem para `TradeRevision`;
4. executar testes de conformidade com fixtures reais versionadas;
5. ligar o resultado reconciliado ao replay receive-time e aos snapshots.

Até lá, este módulo é uma primitiva isolada, não uma autorização para processar revisões de produção.
