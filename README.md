# QMSI — Quantum Market State Indicator

Projeto de pesquisa e desenvolvimento de um modelo clássico **quantum-inspired** para análise de estados de mercado.

> O QMSI não é um computador quântico nem utiliza hardware quântico. A pesquisa investiga se amplitudes complexas, interferência e coerência matemática oferecem informação incremental em relação a modelos clássicos.

## Escopo atual

- Instrumento inicial: WIN — Mini-Índice B3.
- Linguagem: Python.
- Granularidade primária aprovada para a V1: negócios individuais (tick / trade-by-trade).
- O código de dados atualmente existente valida barras OHLCV; ainda não implementa ingestão tick.
- Arquitetura: independente de fornecedor e plataforma.
- Integração com Profit/NTSL: somente após validação do motor em Python.
- Fase atual: **FASE 1 — Data Engineering**.

## Documentação

- [Registro consolidado da conversa e especificação QMSI V1](docs/REGISTRO_INTEGRAL_CONVERSA_QMSI_2026-12-11.md)
- [Especificação Técnica QMSI V1](docs/QMSI_ESPECIFICACAO_TECNICA_V1.md)
- [Data Engineering V1 — contrato e arquitetura](docs/DATA_ENGINEERING_V1.md)

## Estrutura inicial

- `src/qmsi/data_contract.py`: validação inicial do contrato OHLCV canônico.
- `src/qmsi/session.py`: associação explícita ao calendário de sessões.
- `tests/`: testes iniciais do contrato e da sessão.
- `docs/`: especificações e decisões auditáveis.

## Regras fundamentais

1. Dados brutos são imutáveis e preservados.
2. Todo lote registra fonte, período, contrato, timezone e hash.
3. Sessões são atribuídas por calendário versionado, nunca apenas pela data civil.
4. Acumuladores intradiários são reiniciados por sessão e contrato.
5. OHLCV não será apresentado como fluxo agressor real.
6. Dados inválidos são rejeitados ou colocados em quarentena; não são corrigidos silenciosamente.
7. Nenhum modelo será avaliado sem baseline clássico, validação temporal e custos realistas.

## Instalação de desenvolvimento

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
pytest
```

## Estado

A especificação técnica V1 está consolidada para espaço matemático 2D, dados tick e finalidade analítica/probabilística. A base B3 está em atualização; a extração e integração de arquivos WIN permanecem suspensas até conclusão dessa atualização e autorização para retomada. O código de dados atual é um protótipo orientado a barras OHLCV.
