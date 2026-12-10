# 09 — Arquivamento web

Eixo aberto em **16/08/2026**. Guarda **matéria e notícia arquivadas que ancoram registro do codebook** — a cópia local existe contra *link rot*, que é o risco que faz uma âncora de URL apodrecer sem avisar.

A distinção que organiza o material jornalístico do projeto está no `LEIA-ME.md` da pasta `08`: **matéria arquivada que ancora registro é fonte de dado e vem para cá; literatura sobre como a imprensa enquadrou o evento é objeto de análise e fica na 08.**

Os números abaixo foram **medidos em 09/12/2026** sobre os **33 arquivos** da pasta. A tabela do acervo sai do disco e do codebook na mesma data: quem mudar a pasta deve remedir.

---

## A licença destas peças — decidida em 30/10/2026, estendida em 09/12/2026

**Decisão de 30/10/2026: manter as páginas arquivadas, com a razão escrita.** É a saída (a) das três que o item 89.7 da agenda deixou precificadas. A decisão de 21/10/2026, que tirou os PDFs do versionamento, foi sobre PDF; a licença das peças não-PDF deste eixo só foi medida depois, no item 89.7.

**Decisão de 09/12/2026: versionar as vinte páginas coletadas para PT-63 a PT-80**, pelo mesmo critério. Noticiário oficial de órgão público entra como página; imprensa comercial entra só como transcrição de trechos.

### O que cada arquivo declara sobre si — medido em 09/12/2026

| Origem | Arquivos | O que o arquivo declara |
|:--|--:|:--|
| **Agência Brasil** (EBC) | **8** `.html` | **"Todos os direitos reservados"**, em 8 de 8 |
| **Portal de notícias do STF** | **20** `.html` | nenhuma declaração de licença encontrada |
| **Ministério Público Federal** (notícia) | **1** `.html` | nenhuma declaração de licença encontrada |
| **Polícia Federal** (nota) | **1** `.html` | **Creative Commons Atribuição-SemDerivações 3.0 Não Adaptada** (CC BY-ND 3.0): atribuição exigida, sem obras derivadas |
| **Imprensa comercial** | **5** `.md` | são **transcrições ou extrações de trechos**, não cópias das páginas: Estadão (item 77), Correio Braziliense (PT-79 e PT-38), Jurinews (PT-38) e SBT News (PT-80) |

### A razão de manter

**Três coisas sustentam a decisão, e a terceira é o limite dela.**

1. **O conteúdo é comunicação institucional de órgão público.** A **EBC é empresa pública federal**, o **STF é tribunal**, o **MPF e a PF são órgãos do Estado**; o que está arquivado é o noticiário oficial de cada um sobre atos processuais próprios. É material produzido para difusão pública, e a cópia local não compete com nenhuma exploração comercial dele.
2. **O precedente do projeto é coerente, e a distinção que ele usou é esta.** No item 77 o HTML do **Estadão** NÃO entrou — *"versionar o HTML seria redistribuição de jornalismo protegido"* —, e entrou **só a transcrição**. Os dois `.md` de PT-79 e PT-80 seguem o mesmo critério: são trechos com atribuição, e a página não é versionada.
3. **E o preço fica escrito, porque ele é real:** são **30 páginas web num remoto público**, e 8 delas declaram "Todos os direitos reservados" no próprio arquivo. A decisão é de manter sabendo disso. **Se os titulares pedirem a retirada, retira-se** — e nada do aparato se perde: o que ancora registro é a transcrição literal em `fonte_trecho`, que já está no codebook com folha ou seção declarada.

> **A ordem foi errada uma vez, e isto fica registrado.** As três páginas de 25/10/2026 entraram no remoto **antes** de a licença ser lida, e o certo seria o inverso: ler a licença dentro do arquivo, antes de empurrar. O item 89.7 registra a inversão. As vinte de 09/12/2026 foram lidas antes do versionamento, e a tabela acima é o registro dessa leitura.

---

## O que o manifesto vigia — medido em 09/12/2026

**Dos 33 arquivos, 28 estão em `Fontes/MANIFESTO-CORPUS.csv` e 5 estão fora.** Entra no manifesto a peça que algum registro cita em `fonte_local`: a regra é `ancoras_nao_pdf()` em `scripts/gerar_manifesto_corpus.py`. Com as 22 peças novas, o manifesto foi de 107 para 129 linhas.

Os que estão fora são cópias que nenhum registro cita em `fonte_local`: `AgenciaBrasil_2017-07-12_Condenacao-Lula_PT-03A.html`, `AgenciaBrasil_2025-11-22_Prisao-preventiva_PT-58.html`, `AgenciaBrasil_2025-11-25_Cumprimento-pena_PT-58.html`, `STF-noticias_Prisao-domiciliar_PT-60.html`, `STF-noticias_Transferencia-Papuda_PT-59.html`. Elas pertencem a PT-03A, PT-58, PT-59 e PT-60, que se ancoram em PDF no codebook, e a cópia da página fica aqui contra *link rot*. Peça fora do manifesto não entra na checagem 8 do ciclo.

> **O que o sufixo do nome significa, e esta é a convenção — declarada em 30/10/2026 para não ficar sendo inferida do nome do arquivo.** O `_PT-XX` do fim do nome diz **para qual registro a página foi coletada**, e **não** que o registro a declare como âncora. **A página arquivada é seguro contra `link rot`, não a âncora.** Quem lê o nome como declaração de âncora lê o arquivo dizendo algo que o codebook não diz.

## PT-03D deixou de ser exceção

A cópia da fonte de PT-03D está nesta pasta e é citada pelo registro desde 05/11/2026 (agenda, item 108.1). O registro deixou de ser o único sem arquivo vinculado.

---

## Acervo

### Agência Brasil (EBC) — 8 arquivos

| Arquivo | Registros que o citam em `fonte_local` | No manifesto |
|:--|:--|:--|
| `AgenciaBrasil_2017-07-12_Condenacao-Lula_PT-03A.html` | — | não |
| `AgenciaBrasil_2018-04-07_Prisao-Curitiba_PT-03D.html` | PT-03D | sim |
| `AgenciaBrasil_2021-06_Moro-parcial-triplex_PT-06B.html` | PT-06B | sim |
| `AgenciaBrasil_2024-02-01_MPF-arquiva-Ibaneis-e-Torres_PT-63.html` | PT-63 | sim |
| `AgenciaBrasil_2024-08-16_PF-indicia-Torres-e-Vasques_PT-64.html` | PT-64 | sim |
| `AgenciaBrasil_2024-09_Obras-recuperadas_PT-38.html` | PT-38 | sim |
| `AgenciaBrasil_2025-11-22_Prisao-preventiva_PT-58.html` | — | não |
| `AgenciaBrasil_2025-11-25_Cumprimento-pena_PT-58.html` | — | não |

### Portal de notícias do STF — 20 arquivos

| Arquivo | Registros que o citam em `fonte_local` | No manifesto |
|:--|:--|:--|
| `STF-noticias_2025-03-26_Recebimento-Nucleo-1_PT-67.html` | PT-67 | sim |
| `STF-noticias_2025-04-22_Recebimento-Nucleo-2_PT-68.html` | PT-68 | sim |
| `STF-noticias_2025-05-06_Recebimento-Nucleo-4_PT-69.html` | PT-69 | sim |
| `STF-noticias_2025-05-20_Recebimento-Nucleo-3_PT-70.html` | PT-70 | sim |
| `STF-noticias_2025-10-21_Condenacao-Nucleo-4_PT-71.html` | PT-71 | sim |
| `STF-noticias_2025-10-21_Penas-AP-2694_PT-71.html` | PT-71 | sim |
| `STF-noticias_2025-10-23_Carta-rogatoria-Paulo-Figueiredo_PT-74.html` | PT-74 | sim |
| `STF-noticias_2025-11-18_Condenacao-Nucleo-3_PT-72.html` | PT-72 | sim |
| `STF-noticias_2025-11-18_Penas-AP-2696_PT-72.html` | PT-72 | sim |
| `STF-noticias_2025-12-16_Condenacao-Nucleo-2_PT-73.html` | PT-73 | sim |
| `STF-noticias_2025-12-16_Penas-AP-2693_PT-73.html` | PT-73 | sim |
| `STF-noticias_2025-12-17_Julgamentos-concluidos_PT-74.html` | PT-74 | sim |
| `STF-noticias_2025-12-18_Recebimento-bomba-aeroporto_PT-78.html` | PT-78 | sim |
| `STF-noticias_2025-12-26_Preventiva-Silvinei_PT-75.html` | PT-75 | sim |
| `STF-noticias_2026-02-02_ANPP-Nucleo-3_PT-77.html` | PT-77 | sim |
| `STF-noticias_2026-04-24_Cumprimento-Nucleo-2_PT-76.html` | PT-76 | sim |
| `STF-noticias_Penas-16-a-27-anos_PT-56.html` | PT-56 | sim |
| `STF-noticias_Prisao-domiciliar_PT-60.html` | — | não |
| `STF-noticias_Suspeicao-Moro_PT-06B.html` | PT-06B | sim |
| `STF-noticias_Transferencia-Papuda_PT-59.html` | — | não |

### Ministério Público Federal — 1 arquivo

| Arquivo | Registros que o citam em `fonte_local` | No manifesto |
|:--|:--|:--|
| `MPF-noticia_2025-04-22_Recebimento-Nucleo-2_PT-66.html` | PT-66 | sim |

### Polícia Federal — 1 arquivo

| Arquivo | Registros que o citam em `fonte_local` | No manifesto |
|:--|:--|:--|
| `PF-nota_2024-11-21_Lista-de-indiciados_PT-65.html` | PT-65 | sim |

### Imprensa comercial — 5 arquivos, e são transcrição ou extração de trechos

| Arquivo | Registros que o citam em `fonte_local` | No manifesto |
|:--|:--|:--|
| `Correio-Braziliense_2023-10-04_Bomba-condenacao_PT-79.md` | PT-79 | sim |
| `Estadao_2021-03-08_Eduardo-Bolsonaro-nega-atuacao-Capitolio.md` | PT-08 | sim |
| `SBT-News_2026-08-21_Cassacao-aposentadoria_PT-80.md` | PT-80 | sim |
| `Correio-Braziliense_2025-01-08_Prejuizo-STF_PT-38.md` | PT-38 | sim |
| `Jurinews_2025-01-07_Prejuizo-STF_PT-38.md` | PT-38 | sim |

---

*A licença da obra do pesquisador — que não alcança estas peças — está em `../../LICENSE`. O raciocínio de distribuição do corpus está em `../../LICENCA-E-DISTRIBUICAO.md`, e a decisão desta pasta está nos itens 107 e 112 de `../../docs/PENDENCIAS-ANALITICAS.md`.*
