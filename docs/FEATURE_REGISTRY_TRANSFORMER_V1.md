# Feature Registry e Transformer V1

**Estado:** implementação inicial; não representa validação empírica de mercado.

## Contrato

`FeatureSpec` define identificador, coluna de origem, canal, unidade, tipo de janela e versão. `FeatureRegistry` fixa a ordem e rejeita identificadores/colunas duplicados.

`FeatureTransformer` ajusta mediana e IQR exclusivamente no frame passado a `fit`. A transformação é:

`z = (x - mediana_treino) / IQR_treino`

O ajuste falha se o número de observações não ausentes for insuficiente ou se o IQR for zero/inválido. Não introduz escala arbitrária para features constantes.

## Missingness

- Valor ausente permanece NaN na feature transformada.
- Cada feature recebe uma coluna `<feature_id>__missing`, com 1 para ausência e 0 para presença.
- Coluna de origem inexistente é tratada como inteiramente ausente.
- Valores não numéricos não nulos e infinitos são rejeitados.

## Uso sem leakage

Em cada fold cronológico, criar uma nova instância, chamar `fit(train)`, e só então `transform(validation)` e `transform(test)`. Nunca ajustar parâmetros com dados de validação/teste ou com o dataset completo antes da divisão.

## Limitações

- Não resolve dependência entre canais, não harmoniza janelas e não cria rótulos.
- Mediana/IQR é escolha inicial explícita, não afirmação de optimalidade.
- Features com IQR zero são rejeitadas; a decisão de removê-las ou redefini-las deve ser documentada.
- Adaptador para release B3 depende do contrato real publicado pelo repositório B3.
- Testes unitários verificam invariantes do transformer; não demonstram previsão nem vantagem financeira.
