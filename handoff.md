# Handoff — Manifestações 8 de Janeiro

**Escrito em 13/12/2026**, ao fim da sessão de 11 a 13/12, e **atualizado no mesmo dia** após a origem da cópia de 2016 ser declarada (seções 2, 4, 5.5 e 6). Todo estado aqui foi medido nesta data.

> **Antes de afirmar qualquer estado, rode `bash scripts/ciclo.sh` e leia a última linha.** As cifras deste arquivo envelhecem. As listas de tarefas e de decisões não estão aqui: vivem nas seções geradas de `docs/PENDENCIAS-ANALITICAS.md`, que os passos 5 e 6 do ciclo regeneram.

## 1. Objetivo

Reconstruir, por *process tracing*, a cronologia causal do 8 de janeiro de 2023 em Brasília, com marco na Teoria do Processo Político (McAdam, Tarrow, Tilly).

- **Produto central:** o codebook de 105 sub-eventos × 18 campos, em `process_tracing_8jan_eventos.json`. É a fonte única da verdade; CSV, XLSX e SQL são gerados a partir dele. Cada registro é ancorado em documento e página de um corpus de fontes primárias.
- **Relatório:** `reports/process_tracing_8jan_relatorio.md`, escrito à mão. O ciclo confere só os números dele.
- **Artigo:** não escrito. Por decisão de 16/08/2026, é o último item da fila.
- **Pergunta analítica:** por que o dispositivo de segurança do DF respondeu como respondeu. As hipóteses rivais estão em `docs/analise/11_HIPOTESES-RIVAIS-PT-28.md`. Segundo a §6 desse documento, a mais forte é a **H6, descontinuidade administrativa**: a troca do escalão de planejamento em 02 e 03/01/2023. Ela disputa a **H1, omissão dolosa** da cúpula civil do DF, que é o enquadramento do STF. A H3 caiu com PT-19B, e a H5 com PT-41.

## 2. Em que pé está

- **Ciclo:** verde. Última linha do log: `== OK — ciclo completo sem falhas`.
- **Git:** `main` em `53f8562`, igual a `origin/main`, com a árvore limpa. Commits desta data: `78d95bf` (saída do ciclo e este handoff) e `53f8562` (procedência do livro de 2016: envio do autor). Ver a fricção do contador na seção 5. A cópia do livro de 2016 que apareceu na raiz em 13/12 foi para a Lixeira no mesmo dia (seção 5, item 5).
- **Corpus:** 139 peças: 105 PDFs (14.991 p.) e 34 âncoras não-PDF. Documental: 59 peças, sendo 25 PDFs (7.092 p.). Literatura: 80 peças. Cifras de `README.md`, linha 32, e da linha de base da checagem 6.
- **Codebook:** 105 registros. A classe de teste fica no texto de `mecanismo_causal`, por convenção, porque não há coluna para ela. PT-18 e PT-20A têm `CLASSE DE TESTE`, como smoking gun contra a rival de seletividade. PT-28 declara as duas rivais. **PT-19B recebeu classe e rival em 13/12: teste de inferência de sobra (hoop test) contra a H6.**
- **Camada A:** 44 linhas. Estado: 39 LIDO, 2 FICHA e 3 IMPEDIDO. Rota: 42 CORPUS e 2 FECHADO.
- **Ordem de ataque (gerada):** 3 tarefas abertas, na ordem 10, 28 e 16.
  - **10:** obter os textos que o mapa de Gohn (2019) nomeia. O cânone foi reduzido pelo pesquisador em 10/12/2026 a dois livros: Solano (org.) e Campos Mello.
  - **28:** ler e julgar o conjunto da ACLED que o pesquisador pode fornecer.
  - **16:** a redação. Depende das tarefas 3, 4, 5, 6, 9 e 10, e a 10 é a única ainda aberta entre elas. Vem depois da 28 na ordem.
- **Decisões pendentes (gerada):** nenhuma aberta depois de 13/12. O autoteste de `scripts/gerar_decisoes.py` passou a provar a contagem com uma aberta sintética (§5, item 13).
- **Decisões do pesquisador:** (a) e (e) foram decididas em 13/12, por delegação, e estão no ledger. (b) e (d) já estavam lá. (c) foi resolvida pela procedência (§5, item 5).
  - (a) **Decidida em 13/12, por delegação:** fronteira de competência entre o GSI e a SSP-DF, enunciada no registro de PT-20A. As rivais, rotina federal e desmobilização política, ficam para teste.
  - (b) Se a menção "(hoop test)" no registro de PT-28 deve ser escrita por extenso. Decidida: por extenso.
  - (c) ~~Origem documentada da cópia do livro de 2016~~ **Resolvida em 13/12:** o pesquisador declarou que veio de envio do autor. O registro de `PROCEDENCIA` foi reescrito em `53f8562`.
  - (d) Aceitar ou não a leitura de seletividade como teoria de dimensionamento. Aceita pelo pesquisador; a classe de PT-18 e PT-20A depende dela.
  - (e) **Decidida em 13/12, por delegação:** teste de inferência de sobra (hoop test) contra a H6, no registro de PT-19B.
- **Anexo 14 do relatório do interventor:** não está no corpus nem no PDF da Carta Capital. Esse PDF foi baixado e lido em 13/12/2026: é byte a byte o arquivo de `Fontes/03_T0_8-de-janeiro/` (mesmo SHA-256, 62 páginas, texto idêntico), com a lista de anexos nas pp. 61-62 e nenhum anexo reproduzido. O Anexo 14 aparece em duas passagens: na p. 61, como "Atos de nomeação e publicação de férias de Anderson Gustavo Torres, e demais autoridades"; e na p. 58, que o cita para a viagem do secretário a Orlando, "embora não estivesse de férias". Os atos de 02 e 03/01 já estão reproduzidos no corpo, na p. 36 (DODF 02, de 03/01/2023). Segundo o documento 11, §6.2, a separação entre H1 e H6 depende deles. **Conferido em 13/12/2026 no DODF nº 2** (`Fontes/02_T-1_Articulacao/DODF-002_Decreto-02-01-2023_Cupula-SSPDF_2023-01-03.pdf`): o decreto de 02/01/2023, publicado em 03/01, p. 13, troca o secretário executivo, o subsecretário de Inteligência e o subsecretário de Ensino e Gestão de Pessoas. O relatório (p. 36) está certo no essencial, e a tarefa 24 da ordem de ataque estava errada, corrigida em `PENDENCIAS-ANALITICAS.md` §30.1. A CPMI, p. 874, afirma que o nome de Fernando não estava publicado no DODF no dia 8; o nº 2 contradiz isso, e a edição de 09/01 não traz nenhum ato dele. Procurado em buscas abertas em 13/12/2026: não localizado. O Congresso em Foco fala em 15 documentos anexos, e a Folha PE, em 17.

## 3. Arquivos envolvidos

| Arquivo | Papel | Estado |
|:--|:--|:--|
| `process_tracing_8jan_eventos.json` | Codebook, fonte única | Editado: PT-18, PT-20A, PT-28, PT-34 |
| `reports/process_tracing_8jan_relatorio.md` | Relatório, escrito à mão | Editado: frase de smoking gun (linha 224) e tabela (PT-18, PT-20A, PT-41) |
| `docs/analise/11_HIPOTESES-RIVAIS-PT-28.md` | Rivais: §5 reescrita, §7 e os registros de 11/12 | Editado |
| `docs/referencial/03_ADAPTACAO-METODOLOGICA.md` | Adaptação metodológica; §9 trata das duas obras de Beach & Pedersen | Editado |
| `docs/referencial/01_QUADRO-TEORICO-METODOLOGICO.md` | Quadro teórico; §5.2 | Editado |
| `docs/analise/09_CONCEITO-MECANISMO.md` | Conceito de mecanismo; errata de singularidade | Editado |
| `docs/ESTIMATIVA-MULTIDAO-8JAN.md` | Estimativa; linha 89 | Editado |
| `Caderno-de-evidencias/caderno_CPMI_verbatim.md` | Transcrições; linha 557 | Editado à mão, não é gerado |
| `docs/PENDENCIAS-ANALITICAS.md` | Agenda: §27.4 à mão; painel, ordem e decisões gerados | §27.4 editado; o resto é gerado |
| `data/ordem_de_ataque.json` | Ledger de tarefas | Gera a seção *Ordem de ataque* |
| `data/decisoes_abertas.json` | Ledger de decisões | Gera a seção *Decisões pendentes* |
| `data/estado_de_leitura.json` | Censo de leitura: `_leia_me`, `pecas`, `fora_do_corpus` | Editado: livro de 2016 como LIDO_INTEGRAL (13/12) |
| `scripts/gerar_decisoes.py` | Seção de decisões pendentes da agenda; autoteste com três provas negativas | Editado em 13/12: sem aberta, a contagem diz "nenhuma"; prova 3 corrigida (§5, item 13) |
| `data/processed/camada_a_acesso.csv` | Planilha da camada A | Gerado à mão por `localizar_camada_a.py`; o ciclo não o regera |
| `data/processed/triagem_dois.csv` | Triagem dos DOIs; CRLF e BOM, que devem ser preservados | Editado: linha do livro de 2016 |
| `scripts/gerar_codebook.py` | `PROCEDENCIA`, linha 555 | Editado: procedência do livro de 2016 |
| `scripts/localizar_camada_a.py`, `scripts/conferir_planilha_camada_a.py`, `scripts/gerar_ordem_de_ataque.py` | Contagem da camada A | Constante 44, duplicada (seção 5, item 2) |
| `scripts/verificar_integridade.py` | BASE `(105, 14991, 25, 7092)` | Editado |
| `README.md` | Linha 32 (corpus) | Editado |
| `Fontes/LEIA-ME_fontes.md` | Inventário de fontes | **Não editado:** falta o livro de 2016 (seção 5, item 4) |
| `Fontes/05_Bibliografia-teorica/BEACH-PEDERSEN_Causal-Case-Study-Methods_Michigan-2016.pdf` | Livro de 2016 | Gitignored; procedência não verificada (seção 5, item 5) |
| `Fontes/MANIFESTO-CORPUS.csv`, `data/processed/codebook.sql`, `docs/referencial/05_REGISTRO-DE-LEITURA.md`, `reports/AUDITORIA-FONTES.md`, `reports/TABELA-DIADES.md` | Gerados pelo ciclo | Não editar à mão |

## 4. O que mudou

Commits em `main`, em ordem:

- **`54847ee`**: Motta pelo fascículo de 2015. A citação é 2015, e o ano on-line, 2014, fica como nota. O projeto passa a citar a edição de 2013 de Beach & Pedersen, que está no corpus.
- **`9a66507`**: o livro de 2016 entra no corpus, com categoria própria (doc. 03, §9) e camada A com 44 itens. São 17 arquivos.
- **`afde813`**: a justificativa de PT-28 é reescrita. Hoop test é teste de inferência, e passar nele não confirma. Os documentos irmãos foram alinhados, e a frase "reforça o hoop test" saiu dos quatro lugares onde estava.
- **`6f34b37`**: PT-18 e PT-20A ganham classe de teste (smoking gun contra a rival de seletividade). PT-28 declara as duas rivais, com H6 como a mais forte. A frase de smoking gun do relatório vira hoop test, com a razão escrita.
- **`b059f33`**: a célula de PT-41 na tabela do relatório passa a dizer contraste de três minutos, smoking gun contra a incapacidade operacional. Antes, a célula contradizia o próprio texto do relatório.

Fora do git: `Protest logics cover_v1.pdf`, que estava na raiz sem commit, foi para a Lixeira em 11/12. É recuperável.

Nesta data, 13/12, em dois commits:

- **`78d95bf`**: o ciclo regenerou a data e o contador de commits do painel e a data da auditoria de fontes. Este `handoff.md` entrou no git.
- **`53f8562`**: `PROCEDENCIA` do livro de 2016 registra envio do autor, declarado pelo pesquisador e não verificado pela editora. Manifesto e painel foram regenerados pelo ciclo.

## 5. O que deu errado, e por quê

Cada falha traz a causa e o estado. Os itens abertos estão marcados.

1. **FALHA: ciclo vermelho por artefato não regenerado.** Alterei `scripts/localizar_camada_a.py` e não regenerei `data/processed/camada_a_acesso.csv`. O passo 18 divergiu. *Por quê:* tratei o artefato gerado como se se atualizasse sozinho. O ciclo não o regera. *Estado:* corrigido com `--autoteste` e regeneração à mão. **Aberto:** a planilha continua fora do ciclo (memória `pendencias-fora-do-ledger`, item 4).

2. **FALHA: a cifra da camada A copiada em três scripts.** A contagem 43 estava escrita como constante em três arquivos. Com o livro de 2016, a contagem passou a 44, e o passo 5 caiu com `AssertionError: 44`. *Por quê:* a cifra foi escrita à mão em vez de derivada da planilha. *Estado:* corrigida para 44, com data nos comentários. **Aberto:** a constante continua duplicada, e o próximo acréscimo à camada A quebra o ciclo de novo. O conserto é derivar a contagem da planilha.

3. **FALHA: README desatualizado.** Dizia 104 PDFs e 14.536 p., quando medidos eram 105 e 14.991. O passo 12 reprovou. *Por quê:* não atualizei o README junto com o corpus. *Estado:* corrigido na linha 32.

4. **FALHA: livro de 2016 fora do inventário.** A regra 2 do README manda que uma fonte nova entre em `PROCEDENCIA` **e** em `Fontes/LEIA-ME_fontes.md`. Só o primeiro foi feito. O ciclo ficou verde, porque a checagem 3 confere `PROCEDENCIA` e não a prosa do inventário. *Por quê:* confiei que a checagem cobria as duas coisas. *Estado:* **aberto, de propósito.** A convenção do inventário, eixo por eixo, é decisão do pesquisador (memória `pendencias-fora-do-ledger`, item 2). Hoje o eixo 05 não nomeia o Beach de 2013, o Motta de 2015 nem o Almeida de 2003. Acrescentar só o livro de 2016 seria escolher uma convenção sem dizer.

5. **FALHA: o livro de 2016 foi lido e ancorado antes de a origem ser conferida.** A cópia chegou sem comprovante de origem. O nome original do arquivo, conferido na transcrição de 11/12, cita o libgen.li, e o tamanho bate com a cópia de hoje (16.565.083 bytes). Ao mover o arquivo para Fontes eu o renomeei, e o registro de procedência não guardou o nome original: esse erro de registro é meu. Um nome com essa marca é indício, não prova. Eu escrevi antes que a cópia não tinha origem legítima, e isso foi mais forte do que os fatos. Usei a cópia para a leitura, para a seção 9 do doc. 03 e para a passagem sobre hoops, impressa na p. 201, que sustenta a justificativa de PT-28. *Por quê:* a procedência foi registrada depois do uso, e deveria ter sido conferida antes. *Estado:* **origem declarada, não verificada pela editora.** Em 13/12 o pesquisador informou que a cópia de Fontes veio de envio do autor, e o registro de `PROCEDENCIA` foi reescrito em `53f8562`. Em 13/12 ele também mandou para a Lixeira a cópia idêntica que apareceu na raiz (mesmo SHA-256, com nome que cita o libgen.li). Hash prova que são o mesmo arquivo, não de onde ele veio; a declaração do autor é a origem registrada. Se a cópia for trocada um dia, a citação precisa ser reconferida nas passagens que o registro e o doc. 03 usam.

6. **FALHA: frase de smoking gun deixada no relatório.** Na rodada anterior, a frase que dizia que a combinação com os alertas era smoking gun de disfunção não acidental foi só sinalizada, não corrigida. *Por quê:* tratei a ressalva como se fosse a entrega. A frase estava errada pela lógica de Van Evera: a evidência passa no teste e não confirma nada, porque a rival de seletividade e a de descontinuidade também preveem alertas emitidos e dispositivo pequeno. *Estado:* corrigida em `6f34b37`, a pedido.

7. **FALHA: correção sem busca pela formulação.** "Reforça o hoop test" estava em quatro lugares: o JSON (PT-34), a estimativa (linha 89), o relatório (linha 224) e o caderno (linha 557), que a copiou de PT-34. *Por quê:* a formulação foi copiada entre documentos, e eu não a busquei no repositório antes de dar a correção por feita. *Estado:* corrigida em `afde813`.

8. **FALHA: commit publicado com contradição interna.** `6f34b37` foi ao remoto com a célula de PT-41, na tabela do relatório, ainda dizendo "Latência de resposta (smoking gun)". Isso contradizia as linhas 274–278 e 598 do próprio relatório. *Por quê:* conferi a frase que o pesquisador apontou, e não a tabela. E o ciclo não pegou o erro: `conferir_relatorio` confere números, não o rótulo de classe. *Estado:* corrigida em `b059f33`, depois de ciclo verde.

9. **FALHA: oferta feita sobre seção desatualizada.** Ofereci o parágrafo da rival a partir da §5 do doc. 11, que só nomeava seletividade. A §6, de 30/09, já tinha movido a rival mais forte para H6. *Por quê:* não li a versão mais nova do documento antes de oferecer. *Estado:* corrigido na implementação. O registro de PT-28 declara as duas rivais, e avisei disso ao pesquisador.

10. **FALHA (minha invocação): `-I` com script que importa módulo irmão.** `python -I -X utf8 scripts/conferir_planilha_camada_a.py` deu `ModuleNotFoundError`, porque `-I` tira do `sys.path` o diretório do script. *Por quê:* a convenção do projeto, `python -I -X utf8`, não vale para scripts que importam módulo irmão. *Estado:* contornado. **Exceção à convenção:** esses scripts rodam sem `-I`.

11. **FALHA: suposição de estrutura.** Tratei `data/estado_de_leitura.json` como lista. É um dicionário, com `_leia_me`, `pecas` e `fora_do_corpus`. *Por quê:* não inspecionei o arquivo antes de lê-lo. *Estado:* corrigido no mesmo comando, sem efeito no corpus.

12. **FALHA: conceito trocado em documento antigo.** `docs/analise/09_CONCEITO-MECANISMO.md` confundiu "singularidade" com o *level of operation* do livro de 2016. *Por quê:* usei o conceito sem conferi-lo na fonte. *Estado:* corrigido com errata em `9a66507`.

13. **FALHA: autoteste que não podia falhar.** A prova negativa 3 de `scripts/gerar_decisoes.py` passava sempre, porque a mensagem "a decidida sem data passou" contém "sem data", e a prova 2 exigia uma decisão aberta, que deixou de existir quando (a) e (e) foram decididas. *Por quê:* a prova foi escrita sobre o ledger de um dia, e não sobre o mecanismo. *Estado:* corrigido em 13/12. A prova 3 tira a data da cópia antes de testar, e a prova 2 usa uma aberta sintética quando o ledger não tem nenhuma.

**Pendência menor, não falha:** na camada A, a coluna `ano` da linha de Motta continua com 2014, que é a data on-line. A linha traz nota explicando, e a citação é 2015. Decidir se a coluna deve seguir a citação é do pesquisador.

**Fricções conhecidas**, que não são falhas, mas vão voltar:

- **Contador de commits.** O painel mede `git rev-list --count HEAD` antes do commit que o carrega. Por isso o número versionado fica sempre um atrás, e cada commit deixa uma linha de diferença na rodada seguinte. Por essa razão não commitei só o contador.
- **Ciclo verde não prova inventário nem coerência de classe.** A checagem 3 confere `PROCEDENCIA`; `conferir_relatorio` confere números. Ver itens 4 e 8.
- **Planilha da camada A fora do ciclo.** Ver item 1.

## 6. Próximo passo

**A cópia da raiz já foi para a Lixeira em 13/12**, depois de conferido o SHA-256 contra a de Fontes. **A origem da cópia de Fontes já foi declarada** (envio do autor) e registrada em `53f8562`.

**Pendente do pesquisador:** (1) o que a publicação de 03/01 muda em H4 e em H6 (`PENDENCIAS-ANALITICAS.md`, §28.2 e §30.1); (2) se PT-18A ganha a âncora do DODF nº 2, decisão de codificação. O Anexo 14 segue sem fonte aberta localizada.

**Próximo passo:** a convenção do inventário `Fontes/LEIA-ME_fontes.md` (item 4), que é decisão do pesquisador sobre como nomear os eixos. Antes de qualquer commit, rode `bash scripts/ciclo.sh` e leia a última linha. A decisão sobre trocar a cópia por edição da editora ou de biblioteca continua aberta, e destrava a conferência das citações de PT-28.

A ordem de ataque segue 10, 28 e 16. As três dependem de material ou decisão do pesquisador: os dois livros da 10, o conjunto da ACLED da 28, e a 16 vem depois das duas.

**Pendência de procedência em Artigos (não verificada).** `Fontes/Artigos/diani2003.pdf`, `goertz2012.pdf` e `tilly2008.pdf` chegaram em 07/12 com a marca libgen no nome, e os tamanhos batem com as linhas do manifesto (5.530.462, 8.743.497 e 1.023.766 bytes). Hoje estão com nomes limpos, e o manifesto só registra "enviado pelo pesquisador". Não verifiquei quem renomeou nem quando. Decidir se o registro deve guardar a origem é do pesquisador, e a mesma regra vale para a cópia de 2016.
