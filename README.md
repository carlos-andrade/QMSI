# QMSI — Quantum Market State Indicator

Projeto de pesquisa e desenvolvimento de um modelo clássico **quantum-inspired** para análise de estados de mercado.

> O QMSI não é um computador quântico nem utiliza hardware quântico. A pesquisa investiga se amplitudes complexas, interferência e coerência matemática oferecem informação incremental em relação a modelos clássicos.

## Escopo atual

- Instrumento inicial: WIN — Mini-Índice B3.
- Linguagem: Python.
- Granularidade primária aprovada para a V1: negócios individuais (tick / trade-by-trade).
- O contrato canônico de evento tick e o manifesto de proveniência de lotes foram criados; ainda não existe adapter B3 nem ingestão real trade-by-trade.
- O contrato de calendário segmentado está integrado ao escopo dos eventos e às janelas contínuas do Canal P; não contém horários oficiais da B3.
- A auditoria do B3 encontrou amostras diárias BDI por vencimento, mas nenhuma fonte gratuita/autorizada tick comprovada.
- Arquitetura: independente de fornecedor e plataforma.
- Integração com Profit/NTSL: somente após validação do motor em Python.
- Fase atual: **FASE 1 — Data Engineering**, com implementação paralela dos primitivos matemáticos independentes de dados.

## Documentação

- [Registro consolidado da conversa e especificação QMSI V1](docs/REGISTRO_INTEGRAL_CONVERSA_QMSI_2026-12-11.md)
- [Especificação Técnica QMSI V1](docs/QMSI_ESPECIFICACAO_TECNICA_V1.md)
- [Auditoria da fonte B3 para QMSI](docs/B3_SOURCE_AUDIT_QMSI_2026-12-12.md)
- [Data Engineering V1 — contrato e arquitetura](docs/DATA_ENGINEERING_V1.md)
- [Contrato de adaptador de fonte V1](docs/SOURCE_ADAPTER_CONTRACT_V1.md)
- [Replay determinístico point-in-time V1](docs/DETERMINISTIC_REPLAY_V1.md)
- [Contrato de calendário de negociação V1](docs/MARKET_CALENDAR_V1.md)
- [Registro versionado de grades de negociação V1 — histórico](docs/SCHEDULE_REGISTRY_V1.md)
- [Schedule Registry V2 — modelo bitemporal](docs/SCHEDULE_REGISTRY_V2_BITEMPORAL.md)
- [Evidência documental do calendário B3 para WIN — 2026-12-12](docs/B3_CALENDAR_EVIDENCE_QMSI_2026-12-12.md)
- [Manifesto de proveniência de dados V1](docs/DATA_MANIFEST_V1.md)
- [Mathematical Foundations V1](docs/MATHEMATICAL_FOUNDATIONS.md)
- [Auditoria técnica do canal P V1](docs/CHANNEL_P_AUDIT_V1.md)
- [Canal F (Flow) V1 — definição operacional provisória](docs/CHANNEL_F_FLOW_V1.md)
- [Canal V (Volume) V1 — definição operacional provisória](docs/CHANNEL_V_VOLUME_V1.md)
- [Canal L (Location) V1 — definição operacional provisória](docs/CHANNEL_L_LOCATION_V1.md)
- [Canal R (Risk) V1 — definição operacional provisória](docs/CHANNEL_R_RISK_V1.md)
- [Protocolo de dependência entre canais V1](docs/CHANNEL_DEPENDENCE_PROTOCOL_V1.md)
- [Contrato de snapshots sincronizados V1](docs/SYNCHRONIZED_SNAPSHOT_CONTRACT_V1.md)
- [Metodologia de janelas do canal P V1](docs/CHANNEL_P_WINDOW_METHODOLOGY_V1.md)

## Estrutura inicial

- `src/qmsi/data_contract.py`: validação inicial do contrato OHLCV canônico.
- `src/qmsi/data_manifest.py`: manifesto imutável de proveniência, serialização determinística e verificação SHA-256/tamanho do arquivo bruto.
- `src/qmsi/tick_contract.py`: contrato canônico source-neutral para eventos tick; não é um adapter de fornecedor.
- `src/qmsi/market_calendar.py`: calendário versionado com sessões, segmentos contínuos, leilões, pausas, exceções de dias sem sessão e metadados de proveniência por sessão; sem horários oficiais embutidos.
- `src/qmsi/schedule_registry.py`: registro bitemporal de fatos de grade por instrumento, separando vigência de mercado e tempo de conhecimento; registra substituições documentais e resolve consultas point-in-time.
- `config/calendars/b3_win_schedule_versions_2025_2026.json`: sete versões documentais FUT WIN de 2025–2026, com vigência de mercado, tempo de conhecimento e relações de substituição.
- `config/calendars/b3_win_2026_exceptions.json`: 14 datas sem sessão no segmento Listado, sessão especial incompleta de 18/02 e controles negativos de não fechamento.
- `src/qmsi/session.py`: associação de eventos tick ao calendário tabular legado e ao novo calendário segmentado, preservando a classificação intradiária.
- `src/qmsi/core/state.py`: vetores complexos 2D, matrizes de densidade, misturas estatísticas, pureza e entropias; sem mapeamento de mercado ou estimativa de fase.
- `src/qmsi/channels/channel_p.py`: features descritivas causais do canal Price, com proveniência de fonte e rejeição de mistura de feeds, sem score ou previsão.
- `src/qmsi/channels/channel_f.py`: features descritivas de agressor BUY/SELL somente quando classificadas pela fonte; quantidade UNKNOWN, cobertura e source_id são reportados separadamente.
- `src/qmsi/channels/channel_v.py`: contagem, quantidade total, distribuição de tamanho, concentração por negócio e source_id; não calcula volume financeiro.
- `src/qmsi/channels/channel_l.py`: VWAP cumulativa por sessão e localização do último negócio; exige atestado de completude do fluxo desde a abertura.
- `src/qmsi/channels/channel_r.py`: semivariâncias direcionais, drawdown máximo e maior retorno absoluto em janela causal de tempo de relógio; não estima risco futuro.
- `src/qmsi/validation/channel_dependence.py`: correlações de Pearson/Spearman pareadas em features numéricas sincronizadas, com cobertura e status explícitos; não calcula p-valores.
- `src/qmsi/validation/replay.py`: replay point-in-time determinístico por event-time ou receive-time; preserva chegadas tardias e bloqueia revisões não reconciliadas.
- `src/qmsi/validation/synchronized_snapshot.py`: contrato causal de snapshots por canal, alinhamento de decisão, escopo comum e matriz sem imputação de ausências.
- `src/qmsi/channels/windows.py`: seleção causal de janelas por quantidade de negócios e tempo de relógio, com metadados de exposição.
- `src/qmsi/channels/window_comparison.py`: comparação pareada das duas variantes no mesmo instante de decisão, com indisponibilidade explícita.
- `src/qmsi/channels/window_evaluation.py`: agregação descritiva de cobertura e distribuições sobre instantes de decisão fornecidos pelo chamador.
- `docs/CHANNEL_P_PRICE_V1.md`: metodologia, fórmulas, limites e testes do canal P.
- `tests/`: testes do contrato, calendário, sessão, manifesto e invariantes matemáticos.
- `docs/`: especificações e decisões auditáveis.

## Regras fundamentais

1. Dados brutos são imutáveis e preservados.
2. Todo lote registra fonte, período, contrato, timezone e hash.
3. Sessões são atribuídas por calendário versionado, nunca apenas pela data civil.
4. Leilões e pausas não podem ser confundidos com negociação contínua.
5. Acumuladores intradiários são reiniciados por sessão e contrato.
6. OHLCV não será apresentado como fluxo agressor real.
7. Dados inválidos são rejeitados ou colocados em quarentena, com motivo.
8. Nenhum modelo será avaliado sem baseline clássico, validação temporal e custos realistas.
9. Amplitudes internas, scores e probabilidades futuras calibradas são objetos distintos.
10. Um manifesto registra proveniência declarada e integridade do arquivo; não prova autorização, completude ou validade semântica.

## Instalação de desenvolvimento

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
pytest
```

## Estado

A especificação técnica V1 está consolidada para espaço matemático 2D, dados tick e finalidade analítica/probabilística. O contrato canônico tick, o escopo por calendário, os seletores de janela do canal P, o manifesto de proveniência e a integração do calendário segmentado foram implementados e testados com fixtures sintéticas. Foi documentada evidência oficial B3 para a grade FUT WIN vigente desde 03/11/2026; ainda faltam detalhes de fases do call, integração formal das exceções de 2026 e grades históricas anteriores a 03/11/2025 para compor sessões oficiais completas. Janelas estritas do Canal P aceitam somente eventos contínuos e não atravessam leilões, pausas ou segmentos distintos. O canal P continua descritivo: não produz score, amplitude ou previsão. Adapter B3, ingestão real, calendário oficial validado e evidência empírica permanecem pendentes. Não usar BDI diário como tick.


A estrutura de calendário também distingue sessões regulares e especiais. Sessões especiais exigem identificador da grade horária e referência documental específica; os limites efetivos continuam dependentes de evidência oficial e não são inferidos pelo código.


O registro bitemporal de grades FUT WIN cobre atualmente as circulares 014/2025-PRE, 040/2025-PRE, 017/2025-VNC, 040/2025-VNC, 043/2025-VNC, 005/2026-PRE e 050/2026-VNC. A consulta point-in-time distingue a data de negociação da data em que a publicação já era conhecida. A reconstrução anterior a 10/03/2025 permanece bloqueada até concluir a auditoria de fontes anteriores. O registro não constitui calendário diário nem autoriza inferir o término do call eletrônico.


As exceções oficiais de 2026 foram estruturadas em artefato separado, com 14 datas sem sessão no segmento Listado e sessão especial de 18/02 registrada sem inventar horário de encerramento. O artefato ainda não gera calendário diário operacional.


O Schedule Registry V2 substitui a regra temporal unidimensional. A validade usa intervalos inclusivos; o tempo de conhecimento usa [recorded_from, recorded_until), com fim exclusivo. Relações de substituição são explícitas e não eliminam automaticamente a validade histórica de uma publicação para datas anteriores.


O Canal F foi implementado como proposta operacional provisória de Flow. O imbalance usa somente quantidade com agressor classificado; a cobertura e a quantidade UNKNOWN são apresentadas separadamente. Não há inferência de agressor, detecção de absorção ou previsão. A semântica global dos canais ainda não está congelada.


O Canal V foi implementado como proposta operacional provisória. Mede número de negócios, quantidade total, média, mediana, máximo, participação do maior negócio e HHI da distribuição de quantidade por negócio. Não calcula volume financeiro nem identifica participantes; os testes são sintéticos e não representam validação de feed WIN.


O Canal L foi implementado provisoriamente como VWAP cumulativa por sessão. Leilões são excluídos da soma; o acumulador atravessa segmentos contínuos da mesma sessão sem reiniciar. A função exige atestado explícito de completude do fluxo desde a abertura, que não é verificável pelo próprio módulo. Inclinação temporal da VWAP permanece fora desta primeira implementação.


O Canal R foi implementado provisoriamente para descrever assimetria de retornos e drawdown máximo intrajanela. Usa janela por tempo de relógio com duração explícita, não atravessa segmentos e rejeita mistura de fontes. A soma das semivariâncias é a variação realizada média da mesma sequência de retornos já observada pelo Canal P; portanto, a possível contribuição de R está na decomposição assimétrica e na ordem da trajetória, não em informação independente presumida. Testes sintéticos foram adicionados; validação completa em CI e avaliação em feed real WIN permanecem pendentes.


Foi adicionado o protocolo de dependência entre P/F/V/L/R e uma função descritiva de correlação pareada. Cada linha deve representar o mesmo instante de decisão UTC; a janela efetiva de cada canal permanece registrada porque P/F/V usam contagem de negócios, R usa tempo de relógio e L acumula desde a abertura. Não existe ainda matriz calculada sobre dados reais WIN. Correlações não demonstram independência, redundância preditiva ou causalidade.


Os canais P/F/V/R e seus seletores estritos agora rejeitam mistura de fontes no fluxo recebido; P também bloqueia eventos de correção/cancelamento e exige segmento contínuo no caminho calendarizado. F e V expõem `source_id` em suas estruturas de saída. A validação correspondente foi adicionada aos testes.


O contrato de snapshots sincronizados foi implementado com validação de timestamp de decisão, último evento, receção, janela, fonte, contrato, sessão e calendário. Snapshots indisponíveis e features indefinidas permanecem ausentes (NaN), nunca zero. Replay estrito exige timestamp de receção; sem ele, o estudo fica limitado à causalidade por event-time. Os testes são sintéticos.

O conjunto WINZ26 localizado no repositório B3 contém 9 observações BDI EOD esparsas e 4 observações separadas de posições em aberto, transcritas de texto indexado sem rechecagem dos PDFs binários. Não é elegível para os canais intradiários tick P/F/V/L/R. Poderá sustentar estudo diário exploratório após conferência documental, sem inferir fluxo agressor, Cumulative Delta ou VWAP intradiária.
