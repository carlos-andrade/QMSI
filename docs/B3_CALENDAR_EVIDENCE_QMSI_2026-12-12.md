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
