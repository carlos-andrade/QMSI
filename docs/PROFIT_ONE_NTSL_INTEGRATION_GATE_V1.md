# QMSI — Gate de Integração com Profit One / NTSL V1

**Estado:** especificação de integração; nenhum código NTSL foi declarado compilável ou validado.  
**Projeto principal:** QMSI em Python.  
**Plataforma-alvo de visualização/execução futura:** Profit One, por NTSL.  
**Princípio:** o Profit One não compila nem executa módulos Python. A integração exige uma implementação NTSL independente ou um mecanismo externo de comunicação cuja disponibilidade e suporte precisam ser comprovados.

## 1. Decisão de arquitetura

O motor de pesquisa QMSI permanece em Python como implementação de referência. NTSL será uma camada de apresentação e, somente após validação e definição de requisitos operacionais, poderá receber uma implementação reduzida de regras.

Não portar automaticamente o núcleo quantum-inspired para NTSL. Antes de qualquer port, demonstrar que a representação acrescenta informação em Python e identificar quais cálculos são viáveis na linguagem/plataforma de destino.

A implementação NTSL deverá ser tratada como outro runtime, com:
- especificação matemática compartilhada;
- contrato de entradas e saídas;
- testes de equivalência contra vetores de referência Python;
- diferenças de precisão, janela, sessão e disponibilidade documentadas;
- identificação própria de versão.

## 2. O que pode ser compilado

Um arquivo NTSL de indicador ou estratégia pode ser compilado pelo editor do Profit One, desde que use apenas construções, funções e tipos suportados pela versão instalada.

O código Python atual do QMSI, em src/qmsi/, não é fonte compilável pelo Profit One. Não existe conversão automática confiável de Python para NTSL.

Há dois produtos distintos:

1. **Indicador NTSL nativo:** cálculos executados dentro do Profit, limitados aos dados e recursos que a plataforma disponibiliza ao script.
2. **Motor QMSI Python externo:** calcula estados e probabilidades fora do Profit. Uma ponte com Profit só poderá ser proposta depois de comprovar um canal suportado de troca de dados em tempo real. Não presumir que Profit One aceite socket, HTTP, arquivo compartilhado ou chamada Python a partir de NTSL.

## 3. Dependências que bloqueiam um QMSI fiel no Profit One

| Dependência | Estado | Consequência |
|---|---|---|
| Fórmulas finais dos canais P/F/V/L/R | Em auditoria; sem validação empírica WIN | Não há especificação fechada para portar |
| Dados tick WIN autorizados e validados | Pendente | Não se pode reproduzir o QMSI tick-by-tick |
| Identidade do vencimento WIN e rolagem | Pendente de integração | Risco de misturar contratos e sessões |
| Calendário B3 histórico completo e segmentado | Pendente de auditoria dos artefatos | Não há garantia de sessão, leilão ou pausa correta |
| Revisões independentes de TradingCalendar | Sem registry bitemporal próprio | Correções de artefato podem não ser reconstruídas point-in-time |
| Reconciliação de correções/cancelamentos | Pendente de semântica da fonte | Eventos revisados devem continuar bloqueados |
| Disponibilidade de agressor e receive-time | Não comprovada para fonte WIN | Fluxo e replay operacional podem ficar indisponíveis |
| Especificação NTSL da versão instalada | Não inspecionada nesta etapa | Não se deve afirmar compatibilidade sintática |
| Canal Profit ↔ Python | Não comprovado | Não há arquitetura de integração externa aprovada |
| Equivalência numérica Python ↔ NTSL | Não implementada | Nenhum resultado NTSL pode ser considerado equivalente |

## 4. Caminho mínimo até o primeiro artefato compilável

### Etapa A — escolher corretamente o primeiro produto

O primeiro alvo recomendado é um **indicador diagnóstico NTSL**, não uma estratégia automática de ordens. O indicador deve ser deliberadamente identificado como protótipo de barras e não como QMSI validado.

Antes do código:
1. fixar versão exata do Profit One e do manual NTSL aplicável;
2. selecionar quais séries a plataforma fornece ao script (OHLC, volume, quantidade de negócios, agressão, sessão e contrato);
3. escolher um cálculo inicial que dependa apenas de dados comprovadamente disponíveis;
4. formalizar fórmula, unidades, janela, aquecimento, reinício por sessão e comportamento em dados ausentes;
5. definir valores de referência calculados independentemente em Python.

### Etapa B — implementar e compilar

1. criar diretório profit_ntsl/indicators/ separado do pacote Python;
2. criar um indicador NTSL mínimo, sem ordens, sem dependências externas e sem recursos não confirmados;
3. compilar no editor do Profit One;
4. registrar versão da plataforma, mensagem de compilação, parâmetros e arquivo .src;
5. executar em replay/histórico e comparar cada saída com vetores de referência Python;
6. testar fronteiras de sessão, primeiro candle, dados ausentes, zeros, mudanças de contrato e reinicialização;
7. só depois avaliar estratégia e ordens.

A compilação confirma apenas aceitação sintática/estrutural pela plataforma. Não prova equivalência matemática, integridade de dados nem vantagem estatística.

## 5. Contrato de equivalência obrigatório

Cada cálculo portado deverá possuir:
- nome e versão da fórmula;
- entradas exatas e origem;
- unidade e escala;
- tipo de janela e fronteira inclusiva/exclusiva;
- política de aquecimento;
- política de sessão, leilão, pausa e troca de contrato;
- política para dados ausentes e valores inválidos;
- tolerância numérica;
- conjunto de casos de teste com entrada e saída Python esperada;
- relatório de divergências Python/NTSL.

Não aceitar equivalência baseada apenas em inspeção visual do gráfico.

## 6. Limite do primeiro protótipo

Um protótipo que use apenas candles e volume disponíveis no Profit poderá calcular somente features derivadas dessas barras. Ele não poderá ser rotulado como:
- fluxo agressor real, se a origem não fornecer agressor documentado;
- replay operacional por receive-time;
- snapshot P/F/V/L/R sincronizado e validado;
- QMSI tick-by-tick;
- probabilidade calibrada de transição ou reversão.

Se forem usados proxies de barras, seus nomes e saídas deverão declarar explicitamente essa limitação.

## 7. Critérios de liberação

**Gate 1 — Compilação:** código NTSL compila na versão-alvo do Profit One e o arquivo-fonte é preservado.

**Gate 2 — Correção:** casos de teste reproduzíveis demonstram equivalência com a especificação e tolerâncias predefinidas.

**Gate 3 — Dados:** fonte, granularidade, contrato, sessão e limitações estão documentados.

**Gate 4 — Validação:** o cálculo foi avaliado fora da amostra e comparado com baseline apropriado.

**Gate 5 — Execução:** somente após os gates anteriores, testar ordens, custos, slippage, rejeições, latência e risco operacional.

## 8. Próximas ações

1. Fechar o modelo de versões bitemporais dos artefatos TradingCalendar.
2. Formalizar identidade de contrato WIN, vencimento, calendário de rolagem e política de transição entre contratos.
3. Inspecionar o acervo B3 para um arquivo WIN concreto; não presumir que a existência de diretórios ou documentação prova a disponibilidade de negócios individuais.
4. Obter e inspecionar o manual NTSL correspondente à versão instalada do Profit One.
5. Definir o primeiro indicador diagnóstico com entradas realmente disponíveis no Profit.
6. Implementar, compilar e comparar contra fixtures Python antes de chamar o protótipo de QMSI.

## 9. Estado atual

A infraestrutura Python de replay, calendário bitemporal por decisão, snapshots e validações está implementada e passou por 309 testes sintéticos na execução CI 305. Isso não constitui um indicador NTSL, não prova compatibilidade com Profit One e não representa validação com dados reais WIN.

**Conclusão:** ainda não existe um arquivo NTSL QMSI pronto para compilar. O primeiro artefato compilável será um indicador diagnóstico reduzido, especificado a partir das capacidades reais do Profit One e explicitamente separado do motor QMSI validado em Python.
