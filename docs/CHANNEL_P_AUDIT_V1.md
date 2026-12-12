# QMSI — Auditoria técnica do canal P V1

**Data:** 2026-12-12  
**Escopo:** revisão estática do contrato TickEvent, implementação P, testes e configuração de CI.  
**Status:** P V1.1 com escopo de sessão tipado e validação estrita implementados; 58 testes aprovados no commit de teste indicado abaixo.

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

**A. Associação à sessão — mitigada na interface estrita.**  
Foi criada a estrutura imutável `SessionScopedTickEvent` e a função `scope_tick_events`, que atribuem sessão e versão do calendário a partir de intervalos explícitos [abertura, fechamento). Eventos fora do calendário permanecem sem atribuição. A nova função `calculate_scoped_price_features` rejeita eventos sem sessão, janelas com sessões diferentes e janelas com versões de calendário diferentes. A função antiga `calculate_price_features` permanece disponível por compatibilidade e ainda depende do chamador fornecer corretamente o escopo; para uso de produção, preferir a interface estrita.

**B. Empates de timestamp — política estrita na interface nova.**  
A interface estrita rejeita timestamps iguais quando não há sequência numérica nos dois eventos adjacentes, e exige sequência estritamente crescente quando ambos existem. Não ordena nem inventa sequência. A interface de compatibilidade continua apenas sinalizando empates sem sequência.

**C. Janela em número de negócios.**  
A duração cronológica da janela varia com a atividade. Comparações entre períodos podem misturar horizontes efetivos diferentes. Deve-se manter N-negócios como variante e comparar com janelas temporais, sem escolher a variante retrospectivamente pelo melhor resultado.

**D. Precisão numérica.**  
O contrato usa Decimal para preço, mas o cálculo de log-retornos converte razões para float. É adequado para a escala normal de preços do WIN, mas a faixa numérica e os casos extremos ainda não possuem testes específicos.

**E. Interpretação de RV.**  
A variação realizada implementada é a soma dos retornos logarítmicos quadráticos na janela de negócios. Não é volatilidade anualizada, não é uma medida em tempo homogêneo e não deve ser comparada diretamente entre janelas com durações muito diferentes.

### 2.3 Propriedades matemáticas testadas

Foram adicionados testes sintéticos para:
- limites de eficiência assinada e direcional;
- desigualdade entre comprimento do caminho e deslocamento absoluto;
- invariância das eficiências a escala positiva dos preços;
- comportamento numérico em valores sintéticos da ordem de grandeza do WIN.

Esses testes verificam propriedades algébricas da implementação, não desempenho preditivo.

## 3. Estado dos testes e CI

- Os testes sintéticos de P estão versionados.
- O workflow `.github/workflows/tests.yml` executa `python -m pytest -q` em push, pull request ou disparo manual.
- Execução GitHub Actions `49036253000`, commit `cff3c0dd8906cbf71e1e36240dd2a281b81de9e2`: **45 testes aprovados em 0,33 s**.
- Execução GitHub Actions `49037564957`, commit `ba32e92f1c7a6d0adaa1a12bfb7bc8307c8c5556`: **58 testes aprovados em 0,49 s**. Inclui os novos testes de escopo de sessão, ordenação ambígua e invariantes matemáticos de P.
- Ambas as execuções instalaram o pacote e executaram `python -m pytest -q` com sucesso.
- A execução do commit `06c90161359701a361a171e3e4cbc41be7bad99e`, que exporta a nova API no pacote `qmsi.channels`, estava em andamento no momento desta atualização documental; seu resultado deve ser verificado separadamente.

## 4. Pendências remanescentes

1. Confirmar em CI o commit de exportação da API estrita.
2. Validar o calendário oficial B3 a ser usado: fonte, fuso, feriados, sessões especiais, leilões e alterações históricas. O calendário sintético dos testes não é calendário oficial.
3. Avaliar com dados reais a disponibilidade e confiabilidade do sequence_number da fonte. A política estrita pode descartar eventos quando a fonte não oferece ordenação intratimestamp.
4. Comparar janelas por negócios e por tempo com desenho cronológico previamente definido.
5. Fazer testes de robustez e análise de contribuição incremental antes de aprovar normalização e amplitudes.

## 5. Decisão

P permanece como extrator descritivo em estado de protótipo. Não aprovar ainda a conversão de P em amplitude, nem usar suas features como evidência preditiva calibrada. A atribuição de sessão e a política estrita de empate foram implementadas na nova interface. A suíte ampliada passou com 58 testes no commit indicado. P continua sendo extrator descritivo; ainda faltam calendário B3 oficial, avaliação da qualidade de sequência na fonte, comparação entre horizontes e validação empírica. Não aprovar ainda amplitudes nem alegações preditivas.
