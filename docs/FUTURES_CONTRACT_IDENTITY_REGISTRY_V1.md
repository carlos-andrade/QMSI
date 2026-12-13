# Futures Contract Identity Registry V1 — QMSI

**Status:** contrato de dados e registry bitemporal implementados; cadastro oficial WIN e integração obrigatória ao replay ainda pendentes.

## 1. Objetivo

Distinguir a identidade de cada contrato futuro negociável da identidade do produto/ativo subjacente. O registry evita que o mesmo símbolo seja interpretado com metadados contraditórios ao longo do tempo e permite reconstruir o que era conhecido em cada data.

## 2. Modelo

FuturesContractVersion armazena:
- contract_id: identidade única da versão do registro;
- exchange, product_code, symbol e underlying;
- expiry_date, first_trading_date e last_trading_date;
- published_on, recorded_from e recorded_until;
- source_reference;
- tick_size e contract_multiplier opcionais, que permanecem ausentes até fonte confiável.

O período de negociação é inclusivo. O período de conhecimento é [recorded_from, recorded_until), com limite final exclusivo.

FuturesContractRegistry.resolve(symbol, valid_date, known_as_of) exige exatamente uma versão. Lacunas ou ambiguidades geram ContractIdentityUnavailableError.

## 3. Regras de governança

- Não inferir vencimento a partir do código do contrato.
- Não inferir tick size, multiplicador, primeiro ou último dia de negociação.
- Não tratar um símbolo contínuo como contrato negociável.
- Não misturar contratos em um mesmo replay de identidade única.
- Não criar regra de rolagem automática por calendário ou volume sem especificação e evidência próprias.
- Correções de cadastro criam nova versão de conhecimento; não reescrevem decisões históricas.

## 4. Rolagem

A rolagem é uma política analítica separada da identidade contratual. A V1 não decide se a série contínua deve rolar por vencimento, volume, open interest ou data fixa. Essa decisão exige objetivo de série, fonte de volume/OI, regras de liquidez, período de sobreposição e política de ajuste de preços.

Os dados de contratos individuais devem permanecer separados. Uma série contínua derivada precisa registrar contrato dominante, instante efetivo de troca, critério, fonte e método de ajuste.

## 5. Limitações

O registry é um esquema e mecanismo de resolução, não um cadastro oficial. Nenhum contrato WIN foi preenchido com datas ou parâmetros presumidos. Antes de ativar a validação no replay, precisamos importar registros documentados pela B3 ou fonte autorizada, preservar o documento RAW, hash e data de publicação/registro.

## 6. Testes

Fixtures sintéticas cobrem resolução valid-time/knowledge-time, versões corrigidas, sobreposição, lacunas, campos ausentes e serialização determinística. Não comprovam dados reais de contratos WIN.
