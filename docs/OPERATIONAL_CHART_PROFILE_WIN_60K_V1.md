# Perfil Operacional do Gráfico WIN — 60K Trades

**Versão:** V1  
**Status:** configuração visual confirmada por evidência fornecida pelo utilizador.  
**Escopo:** registrar a periodicidade do gráfico operacional; não especifica regras de entrada/saída nem valida indicadores.

## 1. Configuração confirmada

A captura de tela fornecida pelo utilizador exibe no cabeçalho do gráfico a identificação:

`WINZ26 60000T`

Interpretação operacional registrada:

- **Instrumento exibido:** WINZ26.
- **Periodicidade do gráfico:** 60.000 Trades por candle (60K Trades).
- **Plataforma:** Profit, conforme a interface da captura; a edição/licença exata não é determinada apenas pela imagem.
- **Natureza do gráfico:** barras construídas por contagem de negócios, não por intervalo fixo de tempo.
- **Correção de configuração:** a referência anterior a 6K Trades foi explicitamente corrigida; não deve ser utilizada.

A evidência confirma o identificador visual `60000T`. A semântica exata de contagem adotada internamente pela plataforma deve ser considerada conforme a documentação e o comportamento observável do Profit; a captura, isoladamente, não prova detalhes de agregação, filtros ou tratamento de negócios cancelados/corrigidos.

## 2. Separação entre operacional e motor QMSI

A periodicidade 60K é uma característica do gráfico operacional. Ela não altera a granularidade primária definida para o QMSI:

- **Entrada quantitativa desejada:** eventos individuais de negócios, com proveniência, ordenação e timestamps adequados.
- **Representação derivada:** candles de 60.000 negócios podem ser reconstruídos a partir do fluxo individual, desde que a semântica da fonte e da plataforma seja reconciliada.
- **Uso analítico:** comparação entre estados calculados pelo QMSI e a estrutura visual do operacional.
- **Restrição:** OHLC de candles 60K não substitui o fluxo individual e não permite reconstruir agressor, sequência, recepção ou correções/cancelamentos ausentes.

Não se deve alimentar o núcleo do QMSI exclusivamente com candles 60K e alegar que isso satisfaz o requisito de dados trade-by-trade.

## 3. Elementos visíveis na captura

A captura também mostra, na região inferior, rótulos de estudos/indicadores:

- `BM_VOL_DIRECIONAL_EMA25`
- `THREE_TEN`
- `LSD`
- `Cumulative Delta`

O registro desses nomes é apenas descritivo. A imagem não fornece fórmulas, parâmetros completos, fontes de dados, regras de atualização ou validação estatística desses estudos. Nenhuma semântica adicional deve ser presumida.

## 4. Limitações da evidência

A captura de tela:

1. confirma a identificação visual `WINZ26 60000T`;
2. não comprova a disponibilidade de negócios individuais para exportação/API/NTSL;
3. não comprova a edição/licença exata do Profit nem opcionais contratados;
4. não valida a equivalência entre indicadores do Profit e cálculos independentes em Python;
5. não constitui evidência de desempenho, vantagem estatística ou confiabilidade preditiva.

## 5. Consequências para o desenvolvimento

1. Manter 60K Trades como periodicidade de referência do gráfico operacional.
2. Criar futuramente um construtor de barras por contagem de negócios, configurável para 60.000 eventos e com política explícita para sessão, contrato, leilões, correções e cancelamentos.
3. Validar a reconstrução contra barras exportadas da plataforma, usando dados de origem autorizada e comparações determinísticas.
4. Preservar os eventos individuais como fonte primária do QMSI.
5. Não alterar os canais P/F/V/L/R apenas por causa da periodicidade visual do gráfico.

## 6. Próximos gates

- Confirmar edição/licença e opcionais efetivamente disponíveis no Profit.
- Verificar o significado operacional de `Trades()` e os recursos de exportação/API disponíveis na edição instalada.
- Definir e testar a semântica exata de construção de candle 60K.
- Reconciliar contrato WIN, rolagem e calendário antes de comparar barras entre vencimentos.
- Obter uma fonte autorizada de negócios individuais WIN antes de alegar reconstrução histórica trade-by-trade.

**Conclusão:** 60K Trades é o perfil visual operacional confirmado. O QMSI permanece tick-by-tick na camada de dados; 60K é uma agregação derivada para comparação e análise, não um substituto da fonte primária.
