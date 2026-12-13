# QMSI — Quantum Market State Indicator

Projeto de pesquisa e desenvolvimento de um modelo clássico **quantum-inspired** para análise de estados de mercado.

> O QMSI não é um computador quântico nem utiliza hardware quântico. A pesquisa investiga se amplitudes complexas, interferência e coerência matemática oferecem informação incremental em relação a modelos clássicos.

## Escopo atual

- Instrumento inicial: WIN — Mini-Índice B3.
- Linguagem: Python.
- Granularidade primária aprovada para a V1: negócios individuais (tick / trade-by-trade).
- O contrato canônico de evento tick e o manifesto de proveniência de lotes foram criados; ainda não existe adapter B3 nem ingestão real trade-by-trade.
- O contrato de calendário segmentado está integrado ao escopo dos eventos e às janelas contínuas; não contém horários oficiais da B3 completos.
- A auditoria do B3 não identificou fonte gratuita/autorizada tick comprovada.
- Arquitetura: independente de fornecedor e plataforma.
- Integração com Profit/NTSL: somente após validação do motor em Python.
- Fase atual: **FASE 1 — Data Engineering**, com implementação paralela dos primitivos matemáticos independentes de dados.

## Documentação

- [Roadmap técnico QMSI V1](docs/ROADMAP_QMSI_V1.md)
- [Registro consolidado da conversa e especificação QMSI V1](docs/REGISTRO_INTEGRAL_CONVERSA_QMSI_2026-12-11.md)
- [Especificação Técnica QMSI V1](docs/QMSI_ESPECIFICACAO_TECNICA_V1.md)
- [Auditoria da fonte B3 para QMSI](docs/B3_SOURCE_AUDIT_QMSI_2026-12-12.md)
- [Data Engineering V1](docs/DATA_ENGINEERING_V1.md)
- [Contrato de adaptador de fonte V1](docs/SOURCE_ADAPTER_CONTRACT_V1.md)
- [Replay determinístico point-in-time V1](docs/DETERMINISTIC_REPLAY_V1.md)
- [Integração Replay + Calendário V1](docs/REPLAY_CALENDAR_INTEGRATION_V1.md)
- [Snapshot Orchestrator V1](docs/SNAPSHOT_ORCHESTRATOR_V1.md)
- [Resolução bitemporal point-in-time do calendário V1](docs/POINT_IN_TIME_CALENDAR_RESOLUTION_V1.md)
- [Integração Bitemporal Replay → Snapshot V1](docs/BITEMPORAL_REPLAY_SNAPSHOT_INTEGRATION_V1.md)
- [Referência do Manual NTSL V4.4](docs/NTSL_MANUAL_V4.4_REFERENCE.md)
- [Auditoria de compatibilidade Profit One × NTSL](docs/PROFIT_ONE_NTSL_COMPATIBILITY_AUDIT_V1.md)
- [Auditoria aprofundada NTSL 4.4 para QMSI](docs/NTSL_44_DEEP_AUDIT_QMSI.md)
- [Perfil operacional do gráfico WIN — 60K Trades](docs/OPERATIONAL_CHART_PROFILE_WIN_60K_V1.md)
- [Trade-count Bar Builder V1](docs/TRADE_COUNT_BAR_BUILDER_V1.md)
- [Calendar Artifact Registry Bitemporal V1](docs/CALENDAR_ARTIFACT_REGISTRY_BITEMPORAL_V1.md)
- [Futures Contract Identity Registry V1](docs/FUTURES_CONTRACT_IDENTITY_REGISTRY_V1.md)
- [Evidência oficial de vencimentos FUT WIN 2026–2027](docs/B3_WIN_CONTRACT_EXPIRY_EVIDENCE_2026_2027.md)
- [Protótipo diagnóstico NTSL V1](prototypes/ntsl/QMSI_NTSL_DIAGNOSTIC_PROBE_V1.src)
- [Contrato de calendário de negociação V1](docs/MARKET_CALENDAR_V1.md)
- [Schedule Registry V2 — modelo bitemporal](docs/SCHEDULE_REGISTRY_V2_BITEMPORAL.md)
- [Mathematical Foundations V1](docs/MATHEMATICAL_FOUNDATIONS.md)
- [Auditoria integrada dos cinco canais](docs/CHANNELS_FIVE_AUDIT_V1.md)
- [Contrato de snapshots sincronizados V1](docs/CHANNEL_SNAPSHOT_CONTRACT_V1.md)
- [Protocolo de dependência entre canais V1](docs/CHANNEL_DEPENDENCE_PROTOCOL_V1.md)

## Estrutura técnica

- `src/qmsi/tick_contract.py`: contrato canônico source-neutral para eventos tick.
- `src/qmsi/bars/trade_count.py`: agregação de eventos individuais em candles por contagem de negócios, com 60K como referência operacional.
- `src/qmsi/market_calendar.py`: calendário versionado com sessões, segmentos contínuos, leilões, pausas e proveniência.
- `src/qmsi/schedule_registry.py`: registro bitemporal de fatos de grade por instrumento.
- `src/qmsi/calendar_artifact_registry.py`: versionamento bitemporal e hash imutável dos artefatos TradingCalendar.
- `src/qmsi/contract_registry.py`: identidade bitemporal dos contratos futuros, sem inferir metadados ou rolagem.
- `src/qmsi/session.py`: atribuição de sessão e segmento sem modificar eventos de origem.
- `src/qmsi/channels/channel_p.py`: deslocamento, caminho, eficiência e retornos.
- `src/qmsi/channels/channel_f.py`: agressor BUY/SELL documentado pela fonte e cobertura.
- `src/qmsi/channels/channel_v.py`: contagem, quantidade e concentração por negócio.
- `src/qmsi/channels/channel_l.py`: VWAP cumulativa por sessão, dependente de evidência de completude.
- `src/qmsi/channels/channel_r.py`: semivariâncias e drawdown intrajanela.
- `src/qmsi/channels/windows.py`: janelas causais por negócios e tempo.
- `src/qmsi/validation/replay.py`: replay point-in-time por event-time ou receive-time.
- `src/qmsi/validation/replay_calendar.py`: atribuição de calendário aos eventos incrementais do replay.
- `src/qmsi/validation/calendar_resolution.py`: resolução de calendário com validade e conhecimento independentes.
- `src/qmsi/validation/point_in_time_pipeline.py`: replay point-in-time, reclassificação incremental por corte de conhecimento e integração com snapshots.
- `src/qmsi/validation/snapshot.py`: contrato de observações e snapshots sincronizados.
- `src/qmsi/validation/snapshot_adapter.py`: validação de proveniência dos resultados dos canais.
- `src/qmsi/validation/snapshot_orchestrator.py`: orquestra P/F/V/L/R em cada decisão operacional.
- `src/qmsi/validation/event_integrity.py`: gate de integridade pré-cálculo.

## Regras fundamentais

1. Dados brutos são imutáveis e preservados.
2. Todo lote registra fonte, período, contrato, timezone e hash.
3. Sessões são atribuídas por calendário versionado e temporalmente correto.
4. Leilões e pausas não são negociação contínua.
5. Acumuladores intradiários são reiniciados por sessão e contrato.
6. OHLCV não é fluxo agressor real.
7. Dados inválidos são rejeitados ou colocados em quarentena, com motivo.
8. Nenhum modelo é avaliado sem baseline clássico, validação temporal e custos.
9. Amplitudes internas, scores e probabilidades futuras calibradas são objetos distintos.
10. Um manifesto registra proveniência declarada; não prova autorização, completude ou validade semântica.
11. Snapshots são calculados somente com eventos recebidos até a decisão; chegadas tardias não reescrevem decisões anteriores.
12. L permanece indisponível sem atestado externo de completude desde a abertura da sessão.

## Instalação de desenvolvimento

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
pytest
```

## Estado

A infraestrutura de Data Engineering inclui contratos tick, calendário segmentado, Schedule Registry bitemporal, Calendar Artifact Registry bitemporal integrado ao resolvedor point-in-time, identidade bitemporal de contratos futuros, replay determinístico, atribuição de sessão, integridade de eventos, Snapshot Orchestrator e agregação 60K derivada. O pipeline resolve cada evento pela sua data válida usando o conhecimento disponível na decisão, reclassifica o ledger quando o corte diário avança e grava a proveniência do schedule/calendário no snapshot. A CI do pipeline bitemporal e dos registries aprovou **335 testes em 0,91 s** (execução 335, run ID `49146539221`). Os testes usam fixtures sintéticas.

**Ainda não há ingestão real tick WIN, fonte autorizada validada, reconstrução operacional completa do calendário B3, validação empírica dos canais, probabilidades calibradas ou vantagem estatística demonstrada.** BDI diário não substitui tick.
