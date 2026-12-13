# Auditoria de Comparabilidade Temporal dos Canais — V1

## Objetivo

Comparar metadados temporais de observações P/F/V/L/R no mesmo snapshot sem confundir sincronização da decisão com igualdade de exposição.

## O que é reportado

Para cada par de canais disponíveis:
- tipo de janela declarado;
- quantidade de eventos;
- timestamps inicial e final;
- igualdade de tipo, quantidade, limites e parâmetros;
- relação entre intervalos de tempo de evento: limites idênticos, intervalos sobrepostos ou disjuntos.

## Limite epistemológico

O adaptador agora calcula um SHA-256 sobre a sequência ordenada de identificadores quando todos os eventos possuem uma chave homogênea e localmente única. As bases aceitas para comparação exata são `TRADE_ID` e `RAW_PAYLOAD_REFERENCE`. A base `SEQUENCE_NUMBER_UNVERIFIED_SCOPE` pode ser registrada como impressão digital diagnóstica, mas não é considerada prova de equivalência até que o contrato da fonte documente o escopo, a unicidade e as regras de reinicialização da sequência. Sem uma base verificável comum, o resultado permanece `NOT_PROVABLE`.

A sobreposição de intervalos de timestamp é apenas uma relação entre limites temporais. Não demonstra sobreposição exata de negócios, nem igualdade de exposição estatística.

## Interpretação por canal

- P/F/V: classe `TRADE_COUNT`; comparar também o parâmetro `trade_window_size`, limites e contagem.
- R: classe `CLOCK_TIME`; duração e mínimo de eventos devem ser considerados.
- L: classe `SESSION_CUMULATIVE`; a janela começa na sessão, depende de evidência externa de completude e não é diretamente comparável a uma janela móvel.

## Não objetivos

Esta auditoria não estima correlação, causalidade, independência, contribuição incremental ou qualidade preditiva. Não seleciona nem elimina features. Não prova completude do feed.

## Evolução necessária para equivalência exata

Quando o contrato publicado pelo repositório B3 permitir, a próxima versão poderá anexar a cada janela:
- identificadores ou sequência inicial/final;
- contagem de eventos e política para lacunas;
- referência imutável ao lote/partição de origem;
- política de correções e cancelamentos;
- hash do conjunto ordenado de eventos, calculado sobre representação canônica.

Um hash só será evidência útil se a canonicalização, a ordenação, o escopo e a política de correções estiverem formalizados. A coincidência do hash prova igualdade da sequência de identificadores serializada sob a mesma base e identidade de fonte/contrato/sessão/calendário; não prova, isoladamente, completude do feed, unicidade global dos IDs ou ausência de eventos omitidos. Não se presume que o release B3 já forneça esses campos.
