# QMSI — Auditoria técnica do canal P V1

**Data:** 2026-12-12  
**Escopo:** revisão estática do contrato TickEvent, implementação P, testes e configuração de CI.  
**Status:** revisão documental concluída; execução integral da suíte não confirmada.

## 1. Artefatos examinados

- `src/qmsi/tick_contract.py`
- `src/qmsi/channels/channel_p.py`
- `tests/test_channel_p.py`
- `tests/test_tick_contract.py`
- `src/qmsi/session.py`
- `tests/test_session.py`
- `pyproject.toml`
- `.github/workflows/tests.yml`

## 2. Conclusões da revisão estática

### 2.1 Aspectos coerentes

1. O canal recebe eventos `TickEvent` e rejeita objetos de outro tipo.
2. Não reordena silenciosamente a entrada.
3. Rejeita mistura de símbolo ou contrato na janela.
4. Rejeita timestamps regressivos.
5. Quando dois eventos adjacentes têm timestamp igual e ambos possuem sequência, exige sequência estritamente crescente.
6. Preserva negócios com preços repetidos e expõe sua contagem.
7. A janela é limitada aos últimos N eventos, incluindo o evento mais recente.
8. As features são descritivas; não há conversão indevida para probabilidade futura, score direcional ou amplitude complexa.

### 2.2 Riscos e lacunas que permanecem

**A. Associação à sessão não é verificada pelo canal.**  
O parâmetro `session_id` é uma string fornecida pelo chamador. A função não consegue provar que todos os eventos pertencem à sessão indicada. O módulo `session.py` possui atribuição de sessões para DataFrames, mas a interface P não recebe nem valida essa atribuição. Portanto, a separação de pregões depende atualmente de disciplina externa.

**B. Empates de timestamp sem sequência.**  
A implementação contabiliza o empate, mas mantém a ordem recebida. Isso é transparente, porém a ordem intratimestamp pode afetar o caminho de preços, a eficiência e a variação realizada. Esses casos precisam ser quantificados e submetidos a política explícita antes da validação empírica.

**C. Janela em número de negócios.**  
A duração cronológica da janela varia com a atividade. Comparações entre períodos podem misturar horizontes efetivos diferentes. Deve-se manter N-negócios como variante e comparar com janelas temporais, sem escolher a variante retrospectivamente pelo melhor resultado.

**D. Precisão numérica.**  
O contrato usa Decimal para preço, mas o cálculo de log-retornos converte razões para float. É adequado para a escala normal de preços do WIN, mas a faixa numérica e os casos extremos ainda não possuem testes específicos.

**E. Interpretação de RV.**  
A variação realizada implementada é a soma dos retornos logarítmicos quadráticos na janela de negócios. Não é volatilidade anualizada, não é uma medida em tempo homogêneo e não deve ser comparada diretamente entre janelas com durações muito diferentes.

## 3. Estado dos testes e CI

- Os testes sintéticos de P estão versionados.
- O workflow `.github/workflows/tests.yml` executa `python -m pytest -q` em push, pull request ou disparo manual.
- Execução GitHub Actions `49036253000`, commit `cff3c0dd8906cbf71e1e36240dd2a281b81de9e2`: **45 testes aprovados em 0,33 s**. O log confirma instalação do pacote e execução integral da suíte naquele commit.
- Essa execução valida o código presente no commit testado; ela não valida alterações posteriores por retroatividade.
- A tentativa de clonar o repositório no ambiente de execução desta sessão falhou por indisponibilidade de resolução de DNS para `github.com`.
- A execução posterior disparada pelo commit desta auditoria ainda deve ser consultada separadamente.

## 4. Critérios de aceite para P V1.1

1. Resolver a associação verificável de eventos à sessão sem misturar calendário com payload bruto de origem.
2. Definir política para timestamps iguais e sequência ausente: rejeitar, quarentenar ou aceitar com marcação de qualidade; justificar com dados da fonte.
3. Acrescentar testes de propriedades: `-1 <= signed_efficiency <= 1`, `0 <= directional_efficiency <= 1`, `path_length >= abs(net_displacement)` e invariância de escala dos preços para as eficiências.
4. Testar comportamento numérico para limites compatíveis com o domínio de preço do instrumento.
5. Executar toda a suíte em CI e arquivar evidência do resultado.
6. Comparar janelas por negócios e por tempo com desenho cronológico previamente definido.

## 5. Decisão

P permanece como extrator descritivo em estado de protótipo. Não aprovar ainda a conversão de P em amplitude, nem usar suas features como evidência preditiva calibrada. O próximo incremento deve fechar as lacunas A e B, ampliar testes de propriedades e obter uma execução CI verificável. Somente depois iniciar normalização e análise de contribuição incremental.
