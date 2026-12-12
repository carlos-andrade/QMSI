# QMSI — Canal L (Location) V1

**Status:** implementação operacional provisória. A semântica global dos canais P/F/V/L/R ainda não está congelada. O módulo calcula VWAP cumulativa por sessão e localização do último negócio; não produz score, amplitude, estado ou previsão.

## 1. Objetivo

Medir a posição do último preço executado em relação à VWAP intradiária cumulativa. O Canal L é uma referência de localização, não uma regra direcional. Estar acima da VWAP não significa, isoladamente, tendência de alta; estar abaixo não significa tendência de baixa.

## 2. Fórmula

Para negócios contínuos válidos i=1,...,n, desde a abertura da sessão até o instante t:

VWAP_t = [soma(p_i * q_i)] / [soma(q_i)]

Onde p_i é o preço do negócio e q_i sua quantidade. A unidade da VWAP é a mesma unidade de preço da fonte. O numerador soma(p_i*q_i) não é declarado como valor monetário sem confirmação das unidades e do multiplicador contratual.

Distância absoluta:

D_t = P_t - VWAP_t

Distância relativa adimensional:

d_t = (P_t - VWAP_t) / VWAP_t

Localização categórica:
- ABOVE se D_t > 0;
- BELOW se D_t < 0;
- AT se D_t = 0.

P_t é o preço do último negócio contínuo incluído.

## 3. Acumulação e sessão

- A acumulação reinicia em cada sessão e contrato.
- Não é uma média móvel nem uma janela móvel.
- A VWAP agrega todos os negócios contínuos válidos da sessão até o instante da decisão.
- Eventos de leilão podem aparecer na entrada, mas são excluídos do numerador e denominador.
- A acumulação continua entre segmentos contínuos da mesma sessão; uma pausa/leilão não reinicia o acumulador.
- O evento mais recente precisa pertencer a um segmento CONTINUOUS.
- Sessões, versões de calendário, símbolos, contratos e fontes não podem ser misturados.
- Correções e cancelamentos são rejeitados até que exista reconciliação explícita.

A interface calculate_scoped_location_features(events, session_stream_complete=True) exige uma declaração do chamador de que a entrada contém o fluxo completo desde a abertura da sessão até o último negócio. O módulo não consegue provar ausência de negócios perdidos; essa garantia pertence à ingestão, à proveniência e à reconciliação dos dados.

## 4. Inclinação e evolução temporal

A V1 não calcula inclinação da VWAP. A inclinação depende de uma segunda referência temporal definida (por exemplo, diferença entre VWAP em t e t-Δ), com política para ausência de negócios e intervalos irregulares. Não será improvisada como diferença entre dois negócios adjacentes, pois isso confunde mudança de preço executado com evolução da média cumulativa.

A evolução temporal da VWAP será uma extensão separada, depois de definir a janela de relógio e a sincronização dos instantes de observação.

## 5. Entrada e validações

A função calculate_scoped_location_features:
- exige eventos com sessão, calendário e limites de sessão;
- exige cronologia e sequência crescente em timestamps iguais;
- aceita somente eventos TRADE;
- aceita eventos CONTINUOUS e AUCTION; leilões são contados, mas excluídos;
- exige segmento e limites de segmento nos eventos contínuos;
- exige que o evento mais recente seja CONTINUOUS;
- impede mistura de sessão, calendário, símbolo, contrato e fonte;
- não ordena nem corrige a entrada automaticamente.

## 6. Saída

LocationFeatures:
- identidade de símbolo, contrato, fonte, sessão e calendário;
- instante de abertura, primeiro negócio contínuo observado e último negócio;
- número de negócios contínuos e número de eventos de leilão excluídos;
- quantidade cumulativa;
- soma preço × quantidade (unidade composta, não valor financeiro declarado);
- VWAP;
- último preço;
- distância absoluta e relativa à VWAP;
- localização ABOVE, BELOW ou AT.

## 7. Limitações

1. A qualidade da VWAP depende da completude do fluxo desde a abertura.
2. Não inclui cotações, spread, profundidade ou preço executável.
3. Não calcula TWAP.
4. Não calcula volume financeiro.
5. Não identifica suporte/resistência, absorção ou reversão.
6. Não normaliza distância por volatilidade, tick size ou spread.
7. Não produz score, amplitude ou probabilidade futura.
8. Testes sintéticos não validam um feed real do WIN.

## 8. Testes

tests/test_channel_l.py verifica média ponderada, localização acima/abaixo/igual, exclusão de leilão e continuidade do acumulador entre segmentos, declaração de completude, último evento, mistura de contratos/fontes, ordenação temporal, correções/cancelamentos, status inválido e entrada vazia.
