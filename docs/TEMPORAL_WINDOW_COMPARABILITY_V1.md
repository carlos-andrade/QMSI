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

O snapshot atual não transporta a lista completa de identificadores nem os intervalos de sequência dos eventos consumidos por cada feature. Portanto, mesmo quando os limites, contagens e parâmetros coincidem, a equivalência do conjunto de eventos permanece **não demonstrável**. O relatório fixa `event_set_equivalence=NOT_PROVABLE_FROM_SNAPSHOT`.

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

Um hash só será evidência útil se a canonicalização, a ordenação, o escopo e a política de correções estiverem formalizados. Não se presume que o release B3 já forneça esses campos.
