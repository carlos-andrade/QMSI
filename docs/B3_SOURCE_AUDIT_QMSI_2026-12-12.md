# AUDITORIA DE FONTE B3 PARA O QMSI — WIN / GRANULARIDADE TICK

**Data da verificação:** 2026-12-12  
**Repositório auditado:** https://github.com/carlos-andrade/B3  
**Branch:** main  
**Commit observado:** 944b763ce4f270a9e335ab645841bd5737d955b2  
**Repositório consumidor:** https://github.com/carlos-andrade/QMSI  
**Decisões QMSI:** espaço 2D; granularidade tick; natureza analítica/probabilística.

## 1. Resultado executivo

O repositório B3 contém investigação substancial sobre WIN e amostras de BDI por contrato/vencimento. Entretanto, **não foi identificada uma fonte gratuita, autorizada e disponível no repositório que forneça negócios individuais (trade-by-trade) do WIN**.

O BDI fornece evidência diária, em algumas datas individualizada por vencimento, com preços OHLC, preço médio, último, ajuste, volume, quantidade de contratos, quantidade de negócios, posições em aberto e ofertas. Esses campos não são uma fita de negócios: não trazem uma linha por execução, timestamp de cada negócio, sequência de negócios ou agressor por negócio.

Consequência: a base B3 atualmente disponível **não satisfaz a granularidade primária tick aprovada para a QMSI V1**. Não será convertida artificialmente em ticks, nem usada como substituta.

## 2. Estado do repositório B3

Na verificação:
- repositório público, branch padrão main;
- commit mais recente observado: 944b763ce4f270a9e335ab645841bd5737d955b2;
- o README identifica o projeto como ativo, mas com documentação em revisão/normalização;
- Issue #97 permanece aberta, solicitando confirmação formal de autorização e contrato técnico da API Pesquisa por Pregão;
- não havia pull request aberto no snapshot consultado;
- o repositório possui uma automação de descoberta recorrente de fontes gratuitas WINFUT, mas ela pesquisa e verifica fontes: não é um coletor nem prova que exista fonte elegível.

A árvore GitHub retornou truncated=true na consulta recursiva. Por isso, o inventário de dados WIN foi aprofundado pela listagem direta das pastas relevantes, em especial dados/COTAHIST_WIN/, dados/bdi/ e docs/ingestao/.

## 3. Evidência encontrada no acervo WIN

### 3.1 COTAHIST

O B3 mantém auditorias específicas dos arquivos anuais:
- COTAHIST_A2020 analisado: nenhum registro WIN e nenhum registro com os códigos de mercado futuro considerados na auditoria;
- COTAHIST_A2021 analisado: nenhum registro WIN, TPMERC 050/060 ou CODBDI 70/71 na busca documentada;
- o extrator offline WINFUT gerou zero registros nos anos abrangidos pelos manifestos auditados.

Isso não prova ausência em todos os produtos e arquivos da B3, mas prova que os COTAHIST examinados não fornecem a série WIN pretendida. Não repetir a extração dos mesmos arquivos como se fosse uma fonte tick.

Referências:
- docs/ingestao/AUDITORIA_COTAHIST_WINFUT_2026-12-12.md
- dados/COTAHIST_WIN/REVISAO_TECNICA_COTAHIST_BVBG_2026-12-12.md

### 3.2 BDI legado — 2020 a 2022

As amostras auditadas de 2020, 2021 e 2022 mostram WIN em tabelas agregadas de Contratos Minis, com totais de negócios, contratos e volume. As amostras examinadas não apresentam OHLC/ajuste por vencimento individual para WIN.

Não transformar:
- número diário de negócios em eventos individuais;
- contratos negociados em sequência de trades;
- volume financeiro agregado em fluxo agressor;
- uma linha diária em milhares ou milhões de ticks sintéticos.

### 3.3 BDI por vencimento — 2023 a 2026

O B3 documenta tabela diária WIN por vencimento em amostras a partir de 15/12/2023, com confirmações posteriores em 2024, 2025 e 25/11/2026.

A amostra versionada em dados/COTAHIST_WIN/amostras/BDI/ contém:
- BDI_WIN_NEGOCIOS_2026-11-25.csv: uma observação diária para WINZ26;
- BDI_WIN_POSICOES_ABERTAS_2026-11-25.csv: três observações de contratos/vencimentos;
- manifesto com status SAMPLE_ONLY_NOT_FULLY_RECONCILED.

O manifesto declara que os CSVs são transcrição estruturada do conteúdo indexado do PDF oficial, não o PDF bruto nem resultado de parser executado sobre o binário. O original não está armazenado nessa pasta.

A linha diária de WINZ26 contém abertura, mínima, máxima, média, fechamento, ajuste, última oferta de compra/venda, quantidade de negócios, quantidade de contratos e volume financeiro. Não contém timestamp por execução, trade_id, sequência ou agressor individual.

Referências:
- dados/COTAHIST_WIN/README.md
- dados/COTAHIST_WIN/AMPLIACAO_COBERTURA_HISTORICA_BDI_WIN_2026-12-12.md
- dados/COTAHIST_WIN/amostras/BDI/manifest_2026-11-25.json

### 3.4 BVBG.086.01 e BVBG.187.01

- BVBG.086.01 PriceReport: catálogo e layout documentados como relatório diário/EOD completo; campos agregados de preço, quantidade, volume e ajuste. Cobertura histórica específica de WIN em 2020 não foi comprovada por amostra.
- BVBG.187.01 DerivativesSimplifiedPriceReport: relatório diário simplificado de derivativos; WIN aparece na amostra de 11/12/2026. A amostra não prova cobertura contínua de todos os pregões nem granularidade trade-by-trade.

Nenhum desses achados comprova uma fita pública gratuita de negócios individuais WIN.

## 4. Governança e custo — decisões que prevalecem

A documentação vigente do dossiê WIN limita a aquisição a dados gratuitos e de origem B3. Produtos pagos e fontes de terceiros estão excluídos.

- BDI PDF/Acervo: consulta/download manual; coleta automatizada proibida pelo aviso aplicável.
- Pesquisa por Pregão: coleta automatizada suspensa/proibida; Issue #97 permanece aberta para confirmação formal.
- BDI Table API: REVIEW_REQUIRED; não ativar coletor.
- COTAHIST Daily: REVIEW_REQUIRED; downloads automatizados suspensos até confirmação.
- UP2DATA contratado: excluído por ser produto comercial.
- Nelogica Data Solution: documentação identifica oferta histórica tick-by-tick de WINFUT, mas é produto de terceiro/comercial e está expressamente excluída pela matriz de fontes gratuitas e pela decisão de exclusividade B3.
- UMDF e distribuidores pagos: excluídos.

A documentação que identifica a Nelogica como fonte tecnicamente capaz de fornecer tick deve ser lida como descoberta de mercado, não como autorização de uso no projeto B3/QMSI. A decisão posterior de exclusividade B3 e a matriz de custo zero prevalecem para a aquisição atual.

Referências:
- dados/COTAHIST_WIN/DECISAO_EXCLUSIVIDADE_FONTE_B3_2026-12-12.md
- dados/COTAHIST_WIN/ESTRATEGIA_DADOS_GRATUITOS_WIN_2026-12-12.md
- docs/ingestao/MATRIZ_FONTES_GRATUITAS_WINFUT_CVM_2026-12-12.md
- Issue #97: https://github.com/carlos-andrade/B3/issues/97

## 5. Conclusão para a arquitetura QMSI

A decisão de granularidade tick permanece aprovada, mas a fonte primária correspondente ainda não existe no acervo B3 auditado.

O QMSI deverá avançar em duas frentes claramente separadas:

1. **Engenharia de contrato e motor:** implementar contrato canônico de evento tick, validação, sessão e núcleo matemático independente da origem. Testes sintéticos servem para invariantes e lógica; não comprovam qualidade nem desempenho de mercado.
2. **Dados reais:** aguardar uma fonte B3 gratuita, com autorização compatível, que forneça negócio a negócio. BDI diário pode ser mantido como referência EOD independente, nunca promovido a tick.

Não iniciar parser de BDI como tick, não criar coletor automático e não importar os CSVs diários como se fossem negócios individuais.

## 6. Gate para integração de dados reais

A integração só poderá começar quando todos os seguintes itens estiverem satisfeitos:
1. arquivo B3 original contendo negócios individuais de WIN;
2. evidência de custo zero para o utilizador;
3. permissão específica para o método de aquisição utilizado;
4. direitos aplicáveis de armazenamento, retenção, processamento e backtesting;
5. layout e dicionário de campos;
6. identificação de contrato/vencimento;
7. timestamp e precisão temporal;
8. identidade/sequência de negócios ou regra de ordenação documentada;
9. semântica de quantidade e preço;
10. metodologia de agressor, se disponível;
11. amostra real e hash SHA-256;
12. testes de validação e manifesto reproduzível.

## 7. Próxima execução QMSI

- Preservar os módulos OHLCV existentes, sem declará-los tick-compatible.
- Criar o contrato canônico tick independente de fornecedor, explicitamente sem adapter B3.
- Criar testes unitários sintéticos para tipos, timestamps, valores decimais, agressor desconhecido e correções/cancelamentos.
- Associar eventos a sessões com assign_tick_sessions e calendário versionado; essa função genérica já foi implementada, mas ainda não foi exercitada com dados reais B3.
- Não treinar nem calibrar probabilidades de mercado sem dados reais compatíveis com o alvo tick.
- Reavaliar a integração somente quando a automação de descoberta do B3 identificar fonte que passe todos os gates ou quando surgir autorização/documentação nova.

**Conclusão:** a QMSI pode avançar em engenharia e matemática, mas a validação empírica tick está bloqueada por ausência de fonte B3 gratuita e autorizada comprovada. A restrição é de dados e governança, não de capacidade de implementação Python.
