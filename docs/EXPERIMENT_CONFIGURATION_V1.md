# QMSI — Experiment Configuration V1

## Status

Implementação de um envelope imutável de pré-registro. **Não é um classificador**, não define thresholds universais e não valida empiricamente um experimento.

## Objetivo

Congelar, identificar e reproduzir a configuração que gera um conjunto de rótulos. Cada configuração vincula:

- versão do protocolo, código e configuração;
- instrumento, contrato e release de dados;
- SHA-256 do dataset;
- tipo e valor do horizonte (CLOCK_TIME ou TRADE_COUNT);
- métodos versionados de direção de referência e escala passada;
- base de preço;
- política de revisão/cancelamento e fronteira de sessão;
- parâmetros explícitos com unidade e justificativa;
- semente aleatória, quando aplicável.

## Contrato de implementação

`ExperimentConfig` e `ExperimentParameter` são dataclasses congeladas. Os parâmetros são uma tupla ordenada, sem dicionário mutável. `to_dict()` produz representação JSON-compatible; `sha256` calcula o hash de JSON canônico.

O hash identifica o conteúdo da configuração. **Não comprova** que os parâmetros sejam corretos, que o dataset seja autorizado/completo ou que o experimento tenha sido executado.

A ordem dos parâmetros faz parte do artefato e altera o hash. Isso preserva a sequência exata registrada, embora os consumidores possam ordenar parâmetros separadamente para comparação semântica.

## Regras de uso

1. Não criar valores padrão de mercado.
2. Não selecionar parâmetros com base no teste final.
3. Registrar unidades e justificativas; valores sem unidade são inválidos.
4. Vincular a configuração a uma versão e hash de dados.
5. Alteração de qualquer campo gera outro hash e deve ser tratada como novo artefato.
6. O rótulo futuro continua separado dos preditores disponíveis em t.
7. Esta camada não determina precedência entre estados sobrepostos.

## Limites e próxima etapa

O protocolo ainda precisa definir operacionalmente as estatísticas observáveis de cada estado, antes de implementar o classificador. Em particular, desaceleração precisa de comparação temporal normalizada; absorção exige fluxo agressor confiável e resposta de preço; transição precisa de uma distância entre subintervalos definida previamente. Os thresholds devem ser explícitos na configuração do experimento, não embutidos como defaults no código.

Todos os testes desta camada são de engenharia e devem usar fixtures sintéticas. Não representam dados WIN reais nem evidência de capacidade preditiva.
