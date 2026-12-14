# QMSI — Revisão independente do teste de falsificação de interferência V1/V2

**Data:** 2026-12-14  
**Escopo:** avaliação metodológica do combinador de interferência proposto no teste sintético.  
**Status:** candidato reprovado neste desenho; não constitui refutação geral de métodos quantum-inspired.

## 1. Resultado reproduzido na V2

A versão V2 executada usa 6.000 observações sintéticas, cinco folds expansivos, dois cenários (nulo e sinal conhecido), seleção de theta no treino e avaliação agregada out-of-fold.

| Cenário | Modelo | Brier OOF | Log Loss OOF | ECE OOF |
|---|---|---:|---:|---:|
| Nulo | Média simples | 0.27015 | 0.73874 | 0.12127 |
| Nulo | Logística | **0.25026** | **0.69366** | **0.01734** |
| Nulo | Interferência | 0.25965 | 0.71411 | 0.06988 |
| Sinal conhecido | Média simples | 0.16129 | 0.50095 | 0.15663 |
| Sinal conhecido | Logística | **0.13437** | **0.41666** | **0.00834** |
| Sinal conhecido | Interferência | 0.15882 | 0.49485 | 0.15024 |

A interferência venceu a logística em 0/5 folds nos dois cenários. A melhoria mediana de Brier (logística menos interferência) foi -0.00884 no cenário nulo e -0.02524 no cenário com sinal conhecido. A interferência também falhou no critério de calibração.

**Interpretação restrita:** a fórmula testada não demonstrou ganho incremental nas distribuições sintéticas avaliadas. Isso não testa matriz de densidade, coerência, entropia ou outras representações do QMSI.

## 2. Falhas e riscos metodológicos remanescentes

### 2.1 Falta de baseline de prevalência

A comparação atual inclui média simples, logística e interferência, mas não inclui um preditor climatológico que estime a prevalência da classe exclusivamente no treino de cada fold. Esse baseline é obrigatório para distinguir informação preditiva de uma previsão constante bem calibrada.

### 2.2 Otimização de theta

Theta é escolhido por busca em grade no treino de cada fold. Isso é uma seleção de hiperparâmetro, não uma fase física ou fase causal derivada dos canais. A grade contém 0 e 2π, que são equivalentes e duplicam o mesmo candidato. O protocolo deve registrar estabilidade de theta entre folds e sensibilidade à grade; não deve interpretar theta como observável de mercado.

### 2.3 Domínio da fórmula e clipping

A fórmula calcula componentes A e B e aplica clipping inferior em cada componente antes da normalização. Quando A ou B se tornam negativos, o clipping altera a fórmula original e pode criar saturações artificiais próximas de 0 ou 1. A V2 não reporta frequência de clipping. Antes de qualquer uso, o domínio admissível deve ser derivado formalmente. Não se deve ocultar violações com clipping silencioso.

### 2.4 Calibração

ECE com bins de largura fixa é dependente da escolha dos bins e pode ser instável em regiões com poucas observações. O ECE agregado pode ocultar diferenças entre folds. Reportar ECE por fold, contagem por bin, curva de confiabilidade, Brier e Log Loss; acrescentar intervalos de incerteza por bootstrap em blocos temporais quando houver série real. O limite ECE de 0.05 é uma meta de protocolo, não uma constante universal.

### 2.5 Purging e semântica do horizonte

A V2 remove treino quando label_end_order >= primeiro event_order de teste. A regra é conservadora para a fronteira usada, mas só é correta se label_end_order representar efetivamente o último instante em que o rótulo se torna conhecido. O contrato deve definir inclusive a semântica de igualdade, correções tardias, revisões e censura. Em dados reais, a ordem deve ser derivada de timestamps/identificadores de decisão confiáveis, não de uma coluna arbitrária.

### 2.6 Validação de entrada

A função de validação deve testar o tipo de objeto antes de acessar colunas. Para dados reais, exigir identificador/hash do dataset, timestamps UTC ou ordem causal documentada, política de revisão, horizonte e evidência de origem. A ordenação das linhas não prova a cronologia da fonte.

### 2.7 Comparação justa

Os três métodos recebem p1 e p2, mas têm estruturas de ajuste diferentes. A logística ajusta dois coeficientes e intercepto; a interferência ajusta theta em grade; a média não ajusta parâmetros. Registrar número efetivo de parâmetros, procedimento de seleção e custo de ajuste. Todos os modelos devem usar os mesmos folds, observações e regras de censura.

## 3. Decisões de engenharia

1. **Não promover** a fórmula de interferência atual a componente operacional.
2. Manter a regressão logística como baseline provisório, não como modelo final validado.
3. Acrescentar baseline de prevalência por fold.
4. Reportar métricas e calibração por fold, além das agregadas OOF.
5. Instrumentar o domínio da fórmula: proporção de A/B negativos, clipping, saturação e theta selecionado.
6. Remover a duplicidade 0/2π da grade e documentar o espaço de busca.
7. Exigir metadados causais verificáveis para CSV real.
8. Executar primeiro testes sintéticos de propriedade e casos extremos; só depois considerar releases B3.

## 4. Próximo experimento falsificável

Comparar, nos mesmos folds:
- baseline de prevalência treinado por fold;
- média simples;
- regressão logística regularizada;
- combinador de interferência com domínio matemático explícito e sem clipping silencioso.

Critérios devem ser pré-registrados. Reportar Brier, Log Loss, ECE e calibração por fold; intervalo de incerteza; estabilidade de theta; frequência de violações do domínio; e diferença pareada de perda. O teste final permanece intocado.

## 5. Relação com os seis estados

O teste acima investiga apenas uma fórmula de combinação de duas probabilidades sintéticas. Não define nem valida os seis estados de mercado. Os estados permanecem multi-label: continuidade, desaceleração, absorção, exaustão, transição e reversão podem coexistir em uma mesma janela. A engenharia seguinte deve formalizar observáveis e condições de disponibilidade por estado, sem impor precedência artificial.

## 6. Limites

- Nenhum dado WIN real foi usado.
- Nenhuma vantagem estatística ou financeira foi demonstrada.
- O teste não valida causalidade, execução, custos ou slippage.
- A reprovação é específica à fórmula e ao desenho avaliados.
