# Evidência documental do calendário B3 para QMSI — WIN

**Data da auditoria:** 2026-12-12  
**Instrumento:** Futuro Mini de Ibovespa (FUT WIN)  
**Timezone operacional pretendido:** `America/Sao_Paulo`  
**Status:** evidência parcial; ainda não autoriza gerar um calendário diário completo.

## 1. Fonte oficial prioritária identificada

**B3, Ofício Circular 050/2026-VNC, publicado em 13/10/2026.**

Documento oficial:
https://www.b3.com.br/data/files/99/B7/82/67/8A631A103BBB511AAC094EA8/OC%20050-2026-VNC%20NOVOS%20HORARIOS%20DE%20NEGOCIACAO_PT.pdf

O ofício informa que:
- as novas grades de derivativos e ações entram em vigor em 03/11/2026;
- o documento revoga e substitui integralmente o Ofício Circular 005/2026-PRE, de 24/02/2026;
- horários não especificados no ofício permanecem inalterados;
- a pré-abertura começa cinco minutos antes do início da negociação, conforme nota (1) do Anexo 1.

## 2. Evidência específica do WIN

No Anexo 1, seção "Contratos Futuros e de Opções e Operações Estruturadas Referenciados em Índices", linha FUT WIN:
- negociação normal — início: 09:00;
- negociação normal — fim: 18:25;
- call eletrônico — início: 18:25.

Notas aplicáveis à tabela:
- nota (1): pré-abertura inicia cinco minutos antes do início da negociação;
- nota (2): no dia do vencimento, a negociação do contrato vincendo encerra às 18:00;
- nota (4): apuração do preço de ajuste ocorre das 18:00 às 18:15; o preço de ajuste do WIN corresponde ao dos respectivos vencimentos do IND;
- nota (6): correções de operações podem ser efetuadas até 19:00.

**Importante:** a tabela informa o início do call eletrônico, mas a leitura desta publicação isolada não fornece todos os limites da fase de call. A janela de apuração do ajuste também não deve ser interpretada automaticamente como pausa ou leilão. Não criar segmento AUCTION/BREAK para esses intervalos sem fonte adicional que especifique a fase e seus limites.

## 3. Conflito aparente com a página de produto

A página institucional do produto Futuro de Ibovespa apresenta horário 09:00–18:00:
https://www.b3.com.br/pt_br/produtos-e-servicos/negociacao/renda-variavel/mercado-de-acoes/futuro-de-ibovespa.htm

Para a grade vigente a partir de 03/11/2026, a referência específica e posterior é o Ofício Circular 050/2026-VNC, que apresenta 09:00–18:25 para FUT WIN. A página de produto deve ser tratada como informação geral possivelmente não atualizada para essa grade, não como substituta do ofício.

## 4. O que pode e o que não pode ser modelado agora

Pode ser registrado como fato documental versionado:
- instrumento/código: FUT WIN;
- vigência da grade: a partir de 03/11/2026;
- início da negociação normal: 09:00;
- fim da negociação normal: 18:25;
- início do call eletrônico: 18:25;
- início da pré-abertura calculado pela regra documental: 08:55;
- exceção de encerramento do contrato vincendo no vencimento: 18:00;
- janela de apuração do ajuste: 18:00–18:15, como evento de metodologia de ajuste, não como classificação de negociação.

Não pode ser presumido a partir desta evidência isolada:
- fim do call eletrônico;
- início/fim exatos de cancelamento de ofertas no call;
- se a classificação de cada subfase deve ser AUCTION, OTHER ou outro estado;
- calendário de feriados e dias sem sessão;
- todas as exceções de vencimento, exercício e sessões especiais;
- horários históricos anteriores a 03/11/2026;
- se cada negócio do feed tick usa horário local, UTC ou outro padrão — isso depende do layout e contrato do dado.

## 5. Política temporal do QMSI

1. Armazenar instantes canônicos em UTC, preservando o payload original e o timezone/offset de origem.
2. Interpretar horários civis da bolsa com o identificador IANA `America/Sao_Paulo`; não usar offset fixo codificado.
3. Rejeitar timestamps sem timezone/offset no contrato canônico.
4. Não reinterpretar um timestamp UTC como horário local nem aplicar conversão duas vezes.
5. Versionar a grade por data de vigência; não aplicar a grade de novembro de 2026 retroativamente.
6. Manter a data de negociação (`session_date`) separada da data UTC do instante.
7. Não classificar a apuração do ajuste como pausa sem evidência operacional.
8. Manter as sessões/segmentos sem fonte ou sem classificação em quarentena/OUTSIDE_SEGMENT.

## 6. Lacunas e próximos gates

Antes de publicar um calendário WIN utilizável:
- obter documento B3 que esclareça os limites do call eletrônico e fases de cancelamento;
- identificar calendário oficial de feriados e sessões especiais;
- obter as grades anteriores e suas vigências para construir histórico sem retroatividade;
- validar o timezone efetivo do timestamp no layout da fonte de negócios;
- confirmar a regra de encerramento no vencimento e os demais detalhes contratuais aplicáveis;
- criar fixtures derivadas de documentos oficiais, com URL, data de publicação, vigência, hash e trecho de evidência;
- somente então gerar sessões/segmentos de calendário.

## 7. Referências

- Ofício Circular 050/2026-VNC, 13/10/2026, Anexo 1, tabela de índices e notas (1), (2), (4) e (6).
- Ofício Circular 005/2026-PRE, 24/02/2026, expressamente revogado e substituído pelo Ofício 050/2026-VNC.
- Página de produto Futuro de Ibovespa, usada apenas para registrar a divergência com a grade específica mais recente.

Esta documentação registra evidência pública consultada. Não equivale a parecer jurídico, autorização de aquisição de dados ou confirmação de completude do calendário.


## 8. Calendário de feriados e exceções operacionais de 2026

Fontes complementares oficiais:
- Ofício Circular 003/2026-VNC, de 08/01/2026, que publica o calendário de feriados de 2026 e a grade especial da Quarta-feira de Cinzas;
- Ofício Circular 041/2026-VNC, de 30/06/2026, errata que retifica o tratamento de 03/07/2026 no quadro de suspensão do CSD2 e declara as demais informações do calendário inalteradas;
- notícia institucional B3 de 09/01/2026, resumo do calendário anual.

### Datas sem sessão de negociação para o segmento Listado em 2026

O Ofício 003/2026-VNC lista como dias sem negociação:
- 01/01 — Confraternização Universal;
- 16/02 e 17/02 — Carnaval;
- 03/04 — Sexta-feira Santa;
- 21/04 — Tiradentes;
- 01/05 — Dia do Trabalho;
- 04/06 — Corpus Christi;
- 07/09 — Independência do Brasil;
- 12/10 — Nossa Senhora Aparecida;
- 02/11 — Finados;
- 20/11 — Dia Nacional de Zumbi e Consciência Negra;
- 24/12 — Véspera de Natal;
- 25/12 — Natal;
- 31/12 — expediente interno bancário, sem sessão de negociação.

O documento também registra que 09/07/2026 (Revolução Constitucionalista em São Paulo) teve funcionamento normal da B3. Não tratar feriado municipal de São Paulo como fechamento automático do mercado.

A errata 041/2026-VNC corrige a data de Independence Day para 04/07/2026 e exclui 03/07/2026 da relação de suspensão do CSD2. A própria errata declara que as demais informações do calendário permanecem inalteradas. A data 03/07, portanto, não deve ser marcada como dia sem sessão WIN com base no feriado norte-americano.

### Sessão especial — Quarta-feira de Cinzas, 18/02/2026

O Anexo 2 do Ofício 003/2026-VNC define para derivativos financeiros e de commodities:
- pré-abertura/call de abertura: 12:55–13:00;
- início da sessão de negociação: 13:00;
- horários de call de encerramento e demais períodos permanecem conforme a grade então vigente.

Para o WIN, o trecho consultado não fornece um encerramento específico diferente; não inventar um. A data deve ser representada como sessão especial com início documentado às 13:00 e demais limites herdados da grade válida em 18/02/2026, após confirmação documental dessa grade histórica.

## 9. Consequência para o modelo de calendário

O calendário precisa distinguir pelo menos:
- dia normal com sessão;
- dia sem sessão para o segmento Listado;
- sessão especial com horário de abertura alterado;
- exceção de funcionamento local que não fecha a B3;
- alteração posterior por errata.

Uma data sem sessão não deve ser representada por sessão fictícia com zero duração. Deve existir como exceção de calendário com motivo, fonte, vigência e escopo de mercado/segmento. Uma sessão especial deve referenciar a grade horária vigente e sobrescrever somente os campos explicitamente alterados.

## 10. Referências oficiais adicionais

- Ofício Circular 003/2026-VNC, 08/01/2026: https://www.b3.com.br/data/files/FC/55/3B/12/7FE9B9109B5E99B9AC094EA8/OC%20003-2026-VNC%20ERRATA_CALENDARIO%20DE%20FERIADOS%20EM%202026%20E%20FUNCIONAMENTO%20DA%20B3%20EM%2018022026%20QUARTAFEIRA%20DE%20CINZAS_PT.pdf
- Ofício Circular 041/2026-VNC, 30/06/2026: https://www.b3.com.br/data/files/20/57/01/AA/06A1F910ADC36BE9AC094EA8/OC%20041-2026-VNC%20ERRATA%20-%20CALENDARIO%20DE%20FERIADOS%20EM%202026_PT.pdf
- Notícia institucional B3, 09/01/2026: https://www.b3.com.br/pt_br/noticias/calendario-de-negociacao-da-b3-confira-o-funcionamento-da-bolsa-em-2026.htm

As datas acima são fatos do calendário de 2026, não regras recorrentes para outros anos. O calendário deve ser renovado e versionado com as publicações oficiais de cada ano.


## 11. Reconstrução documental da grade WIN — 03/11/2025 a 02/11/2026

A pesquisa das grades anteriores localizou duas publicações adicionais que permitem fechar parte da linha temporal, sem extrapolar para datas anteriores a 03/11/2025.

### Grade publicada em 23/10/2025 — Ofício 043/2025-VNC

- Vigência da grade de derivativos: a partir de 03/11/2025.
- FUT WIN: negociação normal das 09:00 às 18:25.
- Call eletrônico: início às 18:25.
- Pré-abertura: cinco minutos antes do início da negociação, portanto 08:55.
- O Ofício 043/2025-VNC é uma errata do Ofício 040/2025-VNC e declara revogar/substituir o Ofício 040/2025-VNC.

Fonte oficial:
https://www.b3.com.br/data/files/36/22/17/A0/0131A910F51990A9AC094EA8/OC%20043-2025-VNC%20NOVOS%20HORARIOS%20DE%20NEGOCIACAO_PT.pdf

### Grade publicada em 24/02/2026 — Ofício 005/2026-PRE

- Vigência da grade de derivativos: a partir de 09/03/2026.
- O documento revoga e substitui integralmente o Ofício 043/2025-VNC a partir de 09/03/2026.
- FUT WIN: negociação normal das 09:00 às 18:25.
- Call eletrônico: início às 18:25.
- Pré-abertura: cinco minutos antes do início da negociação, portanto 08:55.

Fonte oficial:
https://www.b3.com.br/data/files/E3/B2/C2/12/BC09C910F37907C9AC094EA8/OC%20005-2026%20PRE%20NOVOS%20HORARIOS%20DE%20NEGOCIACAO_PT.pdf

### Linha temporal consolidada

| Período de vigência | Documento aplicável | FUT WIN — negociação normal | Call eletrônico |
|---|---|---|---|
| A partir de 03/11/2025 até 08/03/2026 | 043/2025-VNC | 09:00–18:25 | início 18:25 |
| 09/03/2026 até 02/11/2026 | 005/2026-PRE | 09:00–18:25 | início 18:25 |
| A partir de 03/11/2026 | 050/2026-VNC | 09:00–18:25 | início 18:25 |

A tabela consolida somente os campos explicitamente publicados para FUT WIN. A continuidade dos mesmos horários entre versões **não** significa que o documento anterior continue juridicamente vigente: cada intervalo deve apontar para o documento que efetivamente o rege. O Ofício 050/2026-VNC substitui integralmente o Ofício 005/2026-PRE a partir de 03/11/2026.

### Limite que permanece bloqueante

As três grades consultadas identificam o início do call eletrônico às 18:25, mas não fornecem, nos trechos específicos do FUT WIN aqui examinados, o término completo da fase nem todos os limites de cancelamento de ofertas. Portanto:
- não criar segmento AUCTION com duração presumida;
- não tratar 18:25 como fim do pregão completo;
- não estender a sessão até 19:00 apenas porque correções de operações são permitidas até esse horário;
- não converter a janela de ajuste 18:00–18:15 em pausa de negociação;
- manter eventos fora da negociação contínua sem classificação operacional até obter fonte que defina a fase e seus limites.

O Ofício 043/2025-VNC também não basta para reconstruir o período anterior a 03/11/2025. Essa cobertura histórica continua pendente de fontes anteriores.


## 12. Interpretação rigorosa dos campos da tabela FUT WIN

A leitura das colunas completas do Anexo 1 dos Ofícios 043/2025-VNC e 005/2026-PRE permite qualificar melhor a evidência:

- A tabela contém colunas separadas para cancelamento de ofertas antes da negociação normal, início do call eletrônico, cancelamento de ofertas após o call, negociação estendida D0 e negociação after-hours D+1.
- Na linha FUT WIN, os campos de cancelamento de ofertas, negociação estendida D0 e after-hours D+1 aparecem como traço (–). No registro QMSI, esses campos são classificados como **NOT_SCHEDULED** para a grade publicada, não como horários desconhecidos.
- O campo de encerramento do call eletrônico não existe como coluna independente na tabela. Seu fim é, portanto, **NOT_SPECIFIED**; não pode ser inferido do início do call nem do horário de correção de negócios.
- A pré-abertura às 08:55 é **DERIVED**, aplicando a regra publicada de início cinco minutos antes da negociação normal às 09:00.
- O encerramento normal às 18:25 e o início do call eletrônico às 18:25 são dois fatos distintos publicados na mesma linha. A igualdade dos horários não autoriza o motor a atribuir duração ao call.
- A nota de vencimento indica encerramento às 18:00 para o contrato vincendo; a nota de ajuste indica a janela 18:00–18:15. A janela de ajuste não deve ser classificada automaticamente como pausa ou negociação contínua.

Essa distinção substitui qualquer interpretação anterior que tratasse todos os campos ausentes como simplesmente desconhecidos. O registro de grade mantém a diferença entre valor publicado, valor derivado, fase não programada e dado não especificado.

## 13. Registro versionado de grades

Foi criado config/calendars/b3_win_schedule_versions_2025_2026.json, com três versões e vigências inclusivas:
- 03/11/2025 a 08/03/2026 — Ofício 043/2025-VNC;
- 09/03/2026 a 02/11/2026 — Ofício 005/2026-PRE;
- desde 03/11/2026 — Ofício 050/2026-VNC.

O artefato contém fatos de grade e sua proveniência; **não é um calendário diário de sessões**. A resolução por data seleciona a publicação válida, mas não gera timestamps de sessão nem classifica o call como AUCTION. A construção de sessões continua condicionada à confirmação das demais fases, do calendário anual e das exceções por vencimento.


## 14. Correção de interpretação entre circulares — janela de ajuste

A numeração das notas de rodapé não é estável entre publicações e não pode ser transportada de uma circular para outra.

- No Ofício 043/2025-VNC, a nota (4) vinculada à linha FUT WIN documenta a apuração do preço de ajuste das 18:00 às 18:15.
- No Ofício 005/2026-PRE, a nota (4) tem outro texto: correções de negócios realizados no after-market poderão ser efetuadas até as 19h. Ela **não** documenta a janela de ajuste de 18:00–18:15 para FUT WIN.
- No Ofício 050/2026-VNC, a publicação posterior volta a apresentar a janela de apuração de ajuste das 18:00 às 18:15 na nota aplicável ao WIN.

Consequentemente, no registro versionado:
- 043/2025-VNC: SETTLEMENT_PRICE_WINDOW = DOCUMENTED, 18:00-18:15;
- 005/2026-PRE: SETTLEMENT_PRICE_WINDOW = NOT_SPECIFIED;
- 050/2026-VNC: SETTLEMENT_PRICE_WINDOW = DOCUMENTED, 18:00-18:15.

A versão de fevereiro de 2026 não recebe a janela por herança da grade anterior ou posterior. A correção está refletida no JSON e coberta por teste automatizado.


## 15. Artefato estruturado de exceções WIN para 2026

Foi criado `config/calendars/b3_win_2026_exceptions.json`, separado da grade horária. O arquivo contém 14 datas sem sessão de negociação para o segmento Listado, com motivo e referência B3 individual; inclui também a sessão especial de 18/02/2026 e duas datas explicitamente tratadas como não fechamentos.

A base documental é:
- Ofício 003/2026-VNC: Quadro A e seção 1.1 do Anexo 1 definem feriados/pontos facultativos e a ausência de negociação no segmento Listado;
- Ofício 041/2026-VNC: errata de 30/06/2026, que confirma que os demais quadros permanecem inalterados e corrige 03/07 no quadro CSD2;
- Ofício 003/2026-VNC, Anexo 2, seção 1.1.2: para derivativos financeiros e de commodities em 18/02, pré-abertura/call 12:55–13:00 e início da sessão às 13:00.

### Datas sem sessão incluídas

01/01; 16/02; 17/02; 03/04; 21/04; 01/05; 04/06; 07/09; 12/10; 02/11; 20/11; 24/12; 25/12; 31/12/2026.

A contagem correta é **14 datas**. As datas de 24/12 e 31/12 possuem atividades específicas de Balcão sem contraparte central, mas isso não representa sessão de negociação do segmento Listado nem do FUT WIN.

### Sessão especial de 18/02/2026

O artefato registra apenas fatos:
- pré-abertura/call de abertura de derivativos: 12:55–13:00;
- início da sessão de derivativos: 13:00;
- encerramento específico do FUT WIN: NOT_SPECIFIED neste ofício;
- fim do call eletrônico: NOT_SPECIFIED neste ofício.

O estado é `FACTS_ONLY_NOT_EXECUTABLE`. Não foi criada uma `CalendarSession`: a publicação remete os horários de encerramento à grade então vigente, e o encerramento FUT WIN aplicável em 18/02 ainda precisa de fonte histórica confirmada. O fato de a grade 005/2026-PRE passar a vigorar em 09/03/2026 impede aplicá-la retroativamente à sessão de fevereiro.

### Não fechamentos explicitamente preservados

- 09/07/2026: feriado municipal de São Paulo, com funcionamento normal dos mercados listados;
- 03/07/2026: a errata 041/2026-VNC exclui a data da suspensão do CSD2; não é fechamento do FUT WIN com base nessa errata.

Esses registros não são exceções de sessão. São controles negativos para evitar que um calendário genérico de feriados ou feriados norte-americanos feche indevidamente o WIN.

### Limite de integração

O JSON é um artefato documental validado por testes, não um gerador de calendário diário. Ele ainda precisa de um carregador formal e de integração com `TradingCalendar`. Não criar sessões regulares para todos os dias úteis por inferência de calendário civil. A ausência de uma data no arquivo não prova que houve negociação: significa apenas que não há exceção de fechamento registrada neste artefato.


## 16. Auditoria complementar da cronologia de grades de 2025

Foram localizados documentos oficiais adicionais que demonstram por que a linha temporal de fontes precisa ser tratada com mais rigor do que uma única data de vigência:

| Documento | Publicação | Declaração relevante |
|---|---|---|
| 014/2025-PRE | 18/02/2025 | Grade de derivativos a partir de 10/03/2025; posteriormente revogado pelo 040/2025-PRE. |
| 040/2025-PRE | 25/03/2025 | Anexo I declara grade em vigor desde 10/03/2025; revoga e substitui o 014/2025-PRE. |
| 017/2025-VNC | 26/06/2025 | Anexo I declara grade em vigor desde 10/03/2025; substitui o 040/2025-PRE. |
| 040/2025-VNC | 14/10/2025 | Nova grade de derivativos válida a partir de 03/11/2025; revoga 040/2025-PRE e 017/2025-VNC. |
| 043/2025-VNC | 23/10/2025 | Errata que substitui 040/2025-VNC; vigência da nova grade a partir de 03/11/2025. |

Para FUT WIN, os documentos 040/2025-PRE, 017/2025-VNC e 040/2025-VNC apresentam negociação normal de 09:00 a 18:25 e início do call às 18:25. A grade 043/2025-VNC já consta no registro QMSI para 03/11/2025 em diante.

Fontes oficiais:
- 014/2025-PRE: https://www.b3.com.br/data/files/63/C3/B3/53/16A1591029BEEC39AC094EA8/OC%20014-2025%20PRE%20Novos%20Horarios%20de%20Negociacao%202025%20vf%20%28PT%29.pdf
- 040/2025-PRE: https://www.b3.com.br/data/files/5B/92/A2/7A/2EDC5910D27A8C59AC094EA8/OC%20040-2025%20PRE%20Alteracao%20Janela%20de%20Aprecamento%20S_P%20%28PT%29.pdf
- 017/2025-VNC: https://www.b3.com.br/data/files/23/F0/6B/B8/E7EA7910C2881879AC094EA8/OC%20017-2025-VNC%20Novos%20Hor%C3%A1rios%20de%20Negocia%C3%A7%C3%A3o_PT.pdf
- 040/2025-VNC: https://www.b3.com.br/data/files/A5/90/2C/43/244E9910F5D34899AC094EA8/OC%20040-2025-VNC%20NOVOS%20HORARIOS%20DE%20NEGOCIACAO_PT.pdf
- 043/2025-VNC: https://www.b3.com.br/data/files/36/22/17/A0/0131A910F51990A9AC094EA8/OC%20043-2025-VNC%20NOVOS%20HORARIOS%20DE%20NEGOCIACAO_PT.pdf

### Bloqueio de modelagem identificado

O registro atual usa uma única dimensão temporal (vigência) e impõe `published_on <= effective_from`. Essa regra não representa corretamente publicações posteriores que declaram uma grade "em vigor desde" uma data anterior. O 040/2025-PRE é o caso concreto: publicado em 25/03, mas seu Anexo I declara a grade em vigor desde 10/03.

Não cadastrar o 040/2025-PRE ou o 017/2025-VNC como versões com início 10/03 até corrigir o modelo temporal. Também não deslocar artificialmente o início para a data de publicação: isso confundiria vigência de mercado com disponibilidade documental.

### Correção de arquitetura necessária

A próxima revisão do registro deve separar:
- **valid time:** período em que a grade se aplica ao mercado;
- **transaction/knowledge time:** quando a publicação passou a ser conhecida e registrada pelo sistema;
- **source supersession:** relação explícita entre publicação substituída e publicação substituta.

A resolução deve permitir reproduzir tanto a grade efetiva para uma data de negociação quanto o conjunto de documentos conhecido em uma data de corte. Isso evita perda de proveniência e ambiguidade em auditorias históricas. Até a implementação e os testes dessa semântica bitemporal, a cobertura estruturada de FUT WIN anterior a 03/11/2025 permanece bloqueada.


## 17. Reconstrução bitemporal verificada — grades WIN de março a novembro de 2025

A leitura direta dos documentos oficiais permitiu reconstruir o encadeamento documental e identificar uma diferença material nos parâmetros de vencimento e ajuste entre a grade anterior a novembro e a grade de novembro.

### Publicações e vigências

| Publicação | Data publicada | Vigência da grade WIN | Relação documental |
|---|---:|---|---|
| 014/2025-PRE | 18/02/2025 | Desde 10/03/2025 | Revogada/substituída pela 040/2025-PRE |
| 040/2025-PRE | 25/03/2025 | Grade declarada em vigor desde 10/03/2025 | Substituída pela 017/2025-VNC |
| 017/2025-VNC | 26/06/2025 | Grade declarada em vigor desde 10/03/2025 | Substituída pela 040/2025-VNC |
| 040/2025-VNC | 14/10/2025 | Nova grade a partir de 03/11/2025 | Errata 043/2025-VNC |
| 043/2025-VNC | 23/10/2025 | Nova grade a partir de 03/11/2025 | Errata substitutiva da 040/2025-VNC |

Fontes oficiais:
- 014/2025-PRE: https://www.b3.com.br/data/files/63/C3/B3/53/16A1591029BEEC39AC094EA8/OC%20014-2025%20PRE%20Novos%20Horarios%20de%20Negociacao%202025%20vf%20%28PT%29.pdf
- 040/2025-PRE: https://www.b3.com.br/data/files/5B/92/A2/7A/2EDC5910D27A8C59AC094EA8/OC%20040-2025%20PRE%20Alteracao%20Janela%20de%20Aprecamento%20S_P%20%28PT%29.pdf
- 017/2025-VNC: https://www.b3.com.br/data/files/23/F0/6B/B8/E7EA7910C2881879AC094EA8/OC%20017-2025-VNC%20Novos%20Hor%C3%A1rios%20de%20Negocia%C3%A7%C3%A3o_PT.pdf
- 040/2025-VNC: https://www.b3.com.br/data/files/A5/90/2C/43/244E9910F5D34899AC094EA8/OC%20040-2025-VNC%20NOVOS%20HORARIOS%20DE%20NEGOCIACAO_PT.pdf
- 043/2025-VNC: https://www.b3.com.br/data/files/36/22/17/A0/0131A910F51990A9AC094EA8/OC%20043-2025-VNC%20NOVOS%20HORARIOS%20DE%20NEGOCIACAO_PT.pdf

### Fatos específicos do FUT WIN

Nos Ofícios 014/2025-PRE, 040/2025-PRE e 017/2025-VNC:
- negociação normal: 09:00–18:25;
- início do call eletrônico: 18:25;
- pré-abertura: 08:55, derivada da regra de cinco minutos;
- encerramento do contrato vincendo: 17:00;
- janela de apuração do preço de ajuste: 17:00–17:15.

A publicação 040/2025-PRE de 25/03/2025 altera a janela de apuração do preço de ajuste de contratos futuros de S&P 500, mas seu Anexo I mantém para FUT WIN a grade que declara em vigor desde 10/03/2025. O Ofício 017/2025-VNC reproduz a grade de derivativos em vigor desde 10/03/2025 e declara substituir integralmente o Ofício 040/2025-PRE.

Nos Ofícios 040/2025-VNC e 043/2025-VNC, para a grade válida a partir de 03/11/2025:
- negociação normal: 09:00–18:25;
- início do call eletrônico: 18:25;
- pré-abertura: 08:55;
- encerramento do contrato vincendo: 18:00;
- janela de apuração do preço de ajuste: 18:00–18:15.

Portanto, **o horário de encerramento do contrato vincendo e a janela de ajuste mudam entre a grade válida desde 10/03/2025 e a grade válida desde 03/11/2025**. Não transportar a regra 17:00/17:15 para novembro nem antecipar a regra 18:00/18:15 para a grade anterior.

### Interpretação bitemporal adotada

O arquivo `config/calendars/b3_win_schedule_versions_2025_2026.json` agora registra as publicações históricas de 2025 separadamente, com:
- `effective_from/effective_until`: período de validade no mercado;
- `published_on/recorded_from/recorded_until`: período de conhecimento do documento no registro;
- `supersedes_schedule_ids`: cadeia de substituição documental.

Para as três primeiras publicações, a validade é representada de 10/03/2025 a 02/11/2025, com intervalos de conhecimento sucessivos:
- 014/2025-PRE conhecida desde 18/02 até 25/03;
- 040/2025-PRE conhecida desde 25/03 até 26/06;
- 017/2025-VNC conhecida desde 26/06 em diante para a sua janela de validade.

A data final 02/11/2025 é derivada como o dia anterior à entrada em vigor da nova grade, em 03/11/2025. Para 040/2025-VNC e 043/2025-VNC, a validade é 03/11/2025 a 08/03/2026, com correção documental conhecida em 23/10/2025.

A publicação de uma nova grade futura não apaga a aplicabilidade da grade anterior às datas de negociação anteriores à nova vigência. Por isso, o registro preserva 017/2025-VNC para datas de negociação até 02/11/2025, mesmo após a publicação de 040/2025-VNC em 14/10/2025.

### Evidência e limite

A reconstrução cobre os documentos identificados desde 10/03/2025. Não foi ampliada para 2024 ou anos anteriores. A presença dos documentos no registro demonstra cronologia documental estruturada; não equivale à geração de sessões diárias nem valida timestamps de feed.
