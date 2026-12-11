# Manifestações de 8 de janeiro de 2023: processo, repertórios e resposta institucional

*Repositório de pesquisa — reconstrução cronológico-causal por* process tracing *e análise documental.*

## Resumo

Este repositório documenta uma pesquisa sobre as mobilizações que culminaram na invasão e depredação das sedes dos Três Poderes, em Brasília, em 8 de janeiro de 2023. A investigação adota o *process tracing* (rastreamento de processos) como método de reconstrução cronológico-causal e a Teoria do Processo Político (McAdam, Tarrow e Tilly) como marco analítico. O produto empírico central é um livro de códigos (*codebook*) de **105 sub-eventos × 18 campos**, no qual cada registro é ancorado em folha específica de um corpus de fontes primárias: relatório da CPMI, relatório do interventor federal na segurança pública do Distrito Federal, denúncia da Procuradoria-Geral da República, acórdãos do STF, do TRF-4 e do TSE, decisões de execução penal e balanço do Gabinete do Ministro Alexandre de Moraes.

O artigo ainda não foi redigido. Por decisão de 16/08/2026, a redação é a última etapa da agenda de trabalho.

## 1. Problema de pesquisa

O 8 de janeiro é tratado aqui como culminância de um ciclo de contestação de médio prazo, e não como episódio isolado. A pesquisa parte da seguinte questão:

> Por quais mecanismos causais a articulação prévia, a mobilização de 8 de janeiro e a resposta institucional se encadearam no processo que resultou na invasão das sedes dos Três Poderes?

Subsidiariamente, interessa identificar quem mobilizou, por quais repertórios de ação, contra quais alvos e sob quais enquadramentos, e de que modo o Estado reagiu em cada fase.

## 2. Objetivos

### 2.1 Objetivo geral

Reconstruir, por *process tracing*, o processo sociopolítico das mobilizações de 8 de janeiro de 2023, identificando suas fases de articulação, mobilização e resultados, bem como os atores, repertórios, alvos e mecanismos causais que o caracterizam.

### 2.2 Objetivos específicos

a) **Referencial teórico.** Sistematizar o referencial sobre política contestatória, repertórios de ação coletiva, enquadramento (*framing*) e radicalização política, em sua aplicação ao caso.

b) **Fase de articulação ($T_{-1}$).** Reconstruir, em duas dimensões, as condições prévias da ação: o contexto conjuntural de 2013 a 2022, que abrange as mobilizações contra o governo Dilma Rousseff, o impeachment de 2016, a ascensão de Jair Bolsonaro, as tensões do presidencialismo de coalizão e o impacto da pandemia de COVID-19; e a dimensão logístico-operacional, que abrange convocatórias, acampamentos, financiamento e redes de comunicação após o segundo turno de 2022.

c) **Fase de mobilização e execução ($T_0$).** Mapear os repertórios de ação, a composição dos grupos presentes, a sequência de deslocamentos e rupturas e a dimensão espacial da ação, tanto física quanto virtual.

d) **Alvos e enquadramentos.** Categorizar os alvos (*targets*) da ação coletiva e os enquadramentos que lhes davam sentido, em sua relação com as instituições e com o regime democrático.

e) **Fase de resultados ($T_{+1}$).** Analisar as respostas imediatas do Estado, as respostas judiciais e legislativas e seus efeitos sobre o ciclo contestatório.

f) **Mecanismos causais.** Identificar e declarar os mecanismos que ligam essas fases, com fontes e folhas rastreáveis para cada afirmação.

## 3. Marco teórico e conceitual

A pesquisa se ancora na **Teoria do Processo Político** (McAdam, Tarrow e Tilly), que trata a mobilização como produto da interação entre estruturas de oportunidade política, organização social e processos de enquadramento. O método de inferência é o *process tracing*, cuja formulação adotada segue Beach e Pedersen, na variante de explicação de resultado. O aparato conceitual completo, com definições citadas e a forma como cada conceito se aplica aos registros, está consolidado em [`docs/referencial/`](docs/referencial/00_LEIA-ME.md).

## 4. Desenho metodológico

**Unidade de análise.** O sub-evento é a unidade de registro. Cada registro do codebook é classificado por fase temporal, ator ou grupo, repertório de ação, alvo, enquadramento, mecanismo causal e resposta estatal, e carrega a fonte e a folha que sustentam a classificação.

**Procedimento.** A reconstrução é feita em três fases temporais ($T_{-1}$, $T_0$ e $T_{+1}$), com inferência por mecanismo em cada transição. A codificação preliminar foi conduzida com apoio de modelo de linguagem, sob controle do pesquisador e com conferência de cada registro contra a folha da fonte primária.

**Princípios de rigor.**

1. **Fonte única.** O arquivo `process_tracing_8jan_eventos.json` é a única fonte da verdade. As tabelas derivadas são geradas a partir dele e não são editadas à mão.
2. **Procedência declarada.** Toda fonte nova entra com origem e termos de uso declarados no inventário do corpus.
3. **Cifra conferida na fonte.** Todo número é conferido contra a fonte primária, e não contra outra citação dela.
4. **Sem afirmação sem leitura.** Quando uma peça não pôde ser lida, ela entra apenas como catalogação de metadados, com a limitação escrita.
5. **Julgamento do pesquisador.** Alterações que exigem decisão interpretativa não são executadas automaticamente; são registradas na agenda de pendências.

## 5. Corpus

O corpus reúne **98 PDFs, 14.384 p.** e **34 âncoras não-PDF**. Destas, **25 PDFs / 7.092 p. são fonte documental**; o restante compõe a bibliografia teórica e a literatura do campo, além de material de imprensa, arquivamento web e sínteses. O inventário está em [`Fontes/LEIA-ME_fontes.md`](Fontes/LEIA-ME_fontes.md), e o manifesto com o SHA-256 de cada peça, em [`Fontes/MANIFESTO-CORPUS.csv`](Fontes/MANIFESTO-CORPUS.csv).

A transcrição literal, com página, de cada registro está em [`Caderno-de-evidencias/`](Caderno-de-evidencias/).

## 6. Organização do repositório

| Caminho | Conteúdo |
|:--|:--|
| `Fontes/` | Corpus documental e bibliográfico, de caráter imutável |
| `process_tracing_8jan_eventos.json` | Codebook, fonte única da verdade |
| `data/processed/` | Derivados gerados: CSV, XLSX, SQL do codebook e catálogos auxiliares |
| `Caderno-de-evidencias/` | Transcrições literais com página, por registro |
| `scripts/` | Geradores e verificadores do ciclo de conferência ([ver `scripts/LEIA-ME.md`](scripts/LEIA-ME.md)) |
| `scripts/historico/` | Registro de **28 migrações de uso único** já executadas, não reexecutadas |
| `reports/` | Auditoria de fontes, tabelas de díades e espelho de eventos, figuras e relatório de pesquisa |
| `docs/` | Documento-base, agenda de pendências, dossiês de análise e referencial teórico |
| `docs/referencial/` | Aparato teórico e metodológico consolidado |

## 7. Verificação e reprodutibilidade

```bash
pip install -r requirements.txt
bash scripts/ciclo.sh
```

O ciclo tem **18 passos**: **11 geram** os derivados e as seções geradas dos documentos, e **7 conferem** a consistência do repositório, por meio das **12 checagens estruturais**, das figuras, do relatório, das transcrições contra a folha do PDF, do campo multiorganizacional, das citações do documento de hipóteses rivais e da planilha da camada A contra o ledger. O ciclo falha, com código de saída diferente de zero, se qualquer item divergir. Deve ser executado após toda alteração no JSON ou no corpus.

As cifras de estado deste README são conferidas pela checagem 10 do ciclo, que as compara com o valor medido. O estado completo e sempre atualizado está no painel gerado no alto de [`docs/PENDENCIAS-ANALITICAS.md`](docs/PENDENCIAS-ANALITICAS.md).

## 8. Limites declarados

O desenho é documental e restringe-se ao corpus descrito na seção 5. Três peças não estão disponíveis para leitura integral: os laudos periciais do Instituto de Criminalística (acesso restrito), o inteiro teor da sentença de primeira instância, suprido pela transcrição no acórdão do TRF-4 (p. 395), e o acórdão completo do HC 126.292, documentado por meio da ADC 43/44/54. Nenhuma delas impede a redação do artigo.

## 9. Fontes de terceiros e licença

O corpus reúne documentos públicos de órgãos oficiais e peças de imprensa arquivadas, cada uma com origem e termos declarados no inventário; os direitos permanecem com seus titulares. Os PDFs do corpus não são reproduzidos neste repositório, por razões de licença. O que está versionado são atos oficiais, páginas web arquivadas, uma transcrição e, para cada peça, o SHA-256 e a rota de obtenção.

A licença é **CC BY 4.0** para a prosa, os dados e a documentação (codebook, `docs/`, `reports/`, `data/` e figuras), e **MIT** para os scripts em `scripts/`. A pasta `Fontes/` não é coberta por essas licenças, por se tratar de obra de terceiros. O escopo de cada licença, a atribuição esperada e os limites das transcrições literais estão em [`LICENSE`](LICENSE) e em [`LICENCA-E-DISTRIBUICAO.md`](LICENCA-E-DISTRIBUICAO.md).
