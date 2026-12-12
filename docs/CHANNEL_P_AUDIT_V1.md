# QMSI — Auditoria técnica do canal P V1

**Data:** 2026-12-12  
**Escopo:** revisão estática do contrato TickEvent, implementação P, testes e configuração de CI.  
**Status:** P V1.5 com escopo de sessão, seleção causal TRADE_COUNT/CLOCK_TIME, comparação pareada, avaliação descritiva por sessão e 79 testes sintéticos aprovados.

## 1. Artefatos examinados

- `src/qmsi/tick_contract.py`
- `src/qmsi/channels/channel_p.py`
- `src/qmsi/channels/windows.py`
- `src/qmsi/channels/window_comparison.py`
- `src/qmsi/channels/window_evaluation.py`
- `docs/CHANNEL_P_WINDOW_METHODOLOGY_V1.md`
- `tests/test_channel_p_windows.py`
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

**C. Definição de janela — mitigada no código, validação empírica pendente.**  
A metodologia formaliza duas variantes: últimos N negócios e janela móvel de tempo (t-Δ, t]. Os seletores `select_trade_count_window` e `select_clock_time_window` devolvem eventos e metadados de exposição, sem produzir features ou scores. A janela de relógio exige duração completa desde a abertura da sessão e mínimo de eventos. Ambas as variantes preservam fronteiras de sessão/contrato e não reduzem janelas incompletas. A comparação pareada por instante foi implementada em `compare_price_windows`: ambas as variantes terminam no mesmo timestamp e devolvem features P ou motivo de indisponibilidade. Erros estruturais são propagados, não mascarados como aquecimento insuficiente. A função `evaluate_session_windows` agrega as comparações fornecidas pelo chamador, calculando cobertura relativa aos instantes entregues, razões de indisponibilidade e distribuições descritivas. Não escolhe cadência nem infere instantes ausentes; portanto, não equivale automaticamente à cobertura integral do pregão. A comparação empírica ainda não foi realizada.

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
- Execução GitHub Actions `49037591766`, commit `06c90161359701a361a171e3e4cbc41be7bad99e`: **58 testes aprovados em 0,40 s**.
- Execução GitHub Actions `49038329082`, commit `eb88e0e39d51a5362f0840a6c1e69bd4068f7371`: **71 testes aprovados em 0,45 s**, incluindo seletores de janela e rejeição de correções/cancelamentos não reconciliados.
- Execução GitHub Actions `49038352260`, commit `4de52d49d08ef640219e411e4717a9df36244549`: **71 testes aprovados em 0,62 s**.
- Execução GitHub Actions `49038659448`, commit `dc26f60adea6198c8fb8f693af5ab27f9b9aecaa`: **75 testes aprovados em 0,47 s**, incluindo comparação pareada, indisponibilidade explícita e propagação de entradas inválidas.
- Execução GitHub Actions `49038855509`, commit `afa899b81ef96489e19a40ec7c4e0e3f072b14eb`: **78 testes aprovados em 0,35 s**, incluindo agregação descritiva por sessão e rejeição de timestamps repetidos ou sessões misturadas.
- Execução GitHub Actions `49038931943`, commit `2d4719ab7f45047a3caeab76443c44be8927beee`: **79 testes aprovados em 0,58 s**, incluindo verificação das distribuições agregadas.

## 4. Pendências remanescentes

1. Validar o calendário oficial B3 a ser usado: fonte, fuso, feriados, sessões especiais, leilões e alterações históricas. O calendário sintético dos testes não é calendário oficial.
2. Avaliar com dados reais a disponibilidade e confiabilidade do sequence_number da fonte. A política estrita pode descartar eventos quando a fonte não oferece ordenação intratimestamp.
3. Aplicar o avaliador a dados WIN reais, com instantes de decisão e parâmetros pré-registrados.
4. Comparar empiricamente janelas por negócios e por tempo, com desenho cronológico e controle da dependência temporal.
5. Confirmar semântica de correções/cancelamentos na fonte e implementar reconciliação antes de incluí-los no fluxo.
6. Fazer testes de robustez e análise de contribuição incremental antes de aprovar normalização e amplitudes.
7. Obter dados WIN reais autorizados; nenhum teste sintético comprova qualidade ou utilidade empírica.

## 5. Decisão

P permanece como extrator descritivo em estado de protótipo. Não aprovar ainda a conversão de P em amplitude, nem usar suas features como evidência preditiva calibrada. A atribuição de sessão, a política estrita de empate e os seletores causais de janela foram implementados. A suíte ampliada passou com 79 testes no commit indicado. P continua sendo extrator descritivo; ainda faltam calendário B3 oficial, avaliação da qualidade de sequência na fonte, comparação empírica entre horizontes e validação com dados reais. Não aprovar ainda amplitudes nem alegações preditivas.
