#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Onde ler cada item da camada A — o passo que antecede a leitura.

Passo 3 do encaminhamento do item 11.3 da agenda (tarefa 17 da "Ordem de
ataque") começa aqui. A triagem de `scripts/triar_dois.py` disse *quais* obras
sustentam os mecanismos que o codebook afirma. Ela não disse **onde elas estão**
— e sem isso "ler na fonte" não é uma tarefa, é uma intenção.

POR QUE ESTE SCRIPT EXISTE, E POR QUE ELE NÃO É A LEITURA. A camada A saiu de
metadado de agência: título, veículo, ano, autoria. O projeto já sabe quanto
disso não sobrevive à leitura — as dez fichas de
`docs/analise/08_BIBLIOGRAFIA-METODOLOGICA.md` nomeiam quatro modos de falha,
e a segunda leva de 29/09 nomeou um quinto. Este script não lê nenhuma obra. Ele
responde a pergunta anterior: **desta lista, o que eu consigo abrir?** A resposta
divide a camada A em rotas de acesso, e só a primeira delas permite ficha hoje.

O TERCEIRO REGISTRO, E O QUE ELE ACRESCENTA. A verificação de 29/09 usou dois
eixos — o DOI resolve (CrossRef, DataCite) e o título registrado casa com o
declarado na síntese. Aqui entra um terceiro informante, o **OpenAlex**, que
agrega CrossRef, PubMed, repositórios e o texto aberto quando existe. Ele serve
a duas coisas ao mesmo tempo: dá a rota de acesso e **confere o título uma
terceira vez**, num acervo que não é o que gerou o dado da triagem. Divergência
aqui não condena o item; marca-o para conferência na leitura.

POR QUE OpenAlex E NÃO Unpaywall. A rota de texto aberto do Unpaywall exigiria
`?email=`, isto é, mandar dado pessoal do pesquisador a um terceiro que ele não
pediu. O OpenAlex responde sem identificação — o `mailto` do "polite pool" é
opcional, e pela mesma razão está ausente aqui, como no verificador de DOIs.

AS QUATRO ROTAS, e o que cada uma autoriza:

    CORPUS   o arquivo está em Fontes/. Ficha possível hoje, sem rede.
    ABERTO   há texto integral livre, com licença declarada e URL de PDF.
    VITRINE  o registro diz "acesso aberto" mas só devolve página de destino:
             resumo e metadado do editor, não o texto. Não autoriza ficha.
    FECHADO  não há rota livre. Depende de acesso institucional — e é a maior
             parte, porque a camada A é feita de clássicos e de periódicos de
             movimentos sociais, que não publicam em ouro.

A distinção VITRINE/ABERTO é o ponto do script. "is_oa: true" no registro não
significa texto disponível: significa que alguém declarou abertura em algum
lugar. Sem URL de PDF não há o que ler, e tratar os dois como a mesma coisa
produziria uma lista de leitura que não se pode cumprir — o mesmo defeito de
sempre, a cifra correta no referente errado.

Uso:  python scripts/localizar_camada_a.py [--autoteste]
"""
import csv
import io
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

RAIZ = Path(__file__).resolve().parent.parent
import sys as _s_corpus, os as _o_corpus
_s_corpus.path.insert(0, _o_corpus.path.dirname(_o_corpus.path.abspath(__file__)))
import corpus  # noqa: E402

TRIAGEM = RAIZ / "data/processed/triagem_dois.csv"
CACHE = RAIZ / "data/external/openalex_cache.jsonl"
SAIDA = RAIZ / "data/processed/camada_a_acesso.csv"

# Sem `mailto`: ver o cabeçalho. O OpenAlex atende sem identificação.
UA = "verificador-bibliografico-8jan/1.0 (pesquisa academica; python-urllib)"
API = "https://api.openalex.org/works/doi:"

# Os itens da camada A cujo arquivo está no corpus. A chave é o DOI porque é o
# que a planilha carrega; o valor é o caminho relativo, conferido na execução.
NO_CORPUS = {
    "10.1017/CBO9780511805431":
        "Fontes/05_Bibliografia-teorica/McADAM-TARROW-TILLY_Dynamics-of-Contention_Cambridge-2001.pdf",
    "10.1017/CBO9780511813245":
        "Fontes/05_Bibliografia-teorica/TARROW_O-poder-em-movimento_Vozes-2009.pdf",
    "10.1002/9780470674871.wbespm127":
        "Fontes/05_Bibliografia-teorica/SNOW-DELLA-PORTA-KLANDERMANS-McADAM_"
        "Wiley-Blackwell-Encyclopedia-of-Social-and-Political-Movements_2013.pdf",
    # Entrou no corpus em 13/10/2026. A rota que o REGISTRO declara para esta peca
    # e o PDF da Wiley, que devolve 403; a rota que serviu o arquivo foi o deposito
    # de Amsterdam, no campo `locations`. Declarar CORPUS aqui diz o que e verdade
    # hoje -- o arquivo esta em Fontes/ -- em vez de repetir a rota do registro.
    "10.1002/9781119168577.ch22":
        "Fontes/05_Bibliografia-teorica/SNOW-VLIEGENTHART-KETELAARS_"
        "The-framing-perspective-on-social-movements_Wiley-Blackwell-Companion-2ed_2019.pdf",
    # OS OITO DA MOBILIZATION, entregues pelo pesquisador em 28/10/2026
    # pelo pedido do dia anterior. A rota do REGISTRO e FECHADO nos oito --
    # medido na API do OpenAlex antes de pedir: `oa_status = closed` nos oito
    # e ZERO depositos abertos entre os treze que ele lista. CORPUS aqui diz
    # o que e verdade hoje: o arquivo esta em Fontes/.
    "10.17813/maiq.14.3.kx87723664558jm4":
        "Fontes/05_Bibliografia-teorica/"
        "BROER-DUYVENDAK_Discursive-opportunities-feeling-rules_Mobilization-14-3_2009.pdf",
    "10.17813/maiq.15.1.86260543m3110705":
        "Fontes/05_Bibliografia-teorica/"
        "JUNG_Disentangling-protest-cycles_Mobilization-15-1_2010.pdf",
    "10.17813/maiq.16.1.74v41g7nl3722775":
        "Fontes/05_Bibliografia-teorica/"
        "BEISSINGER_Mechanisms-of-Maidan_Mobilization-16-1_2011.pdf",
    "10.17813/maiq.17.1.u7rw348t8200174h":
        "Fontes/05_Bibliografia-teorica/"
        "ALIMI-BOSI-DEMETRIOU_Relational-dynamics-processes-of-radicalization_Mobilization-17-1_2012.pdf",
    "10.17813/maiq.19.1.x74278226830m69l":
        "Fontes/05_Bibliografia-teorica/"
        "SNOW-BENFORD-McCAMMON-HEWITT-FITZGERALD_Framing-perspective-25-anos_Mobilization-19-1_2014.pdf",
    "10.17813/1086-671x-24-3-251":
        "Fontes/05_Bibliografia-teorica/"
        "KRIESI-HUTTER-BOJAR_Contentious-episode-analysis_Mobilization-24-3_2019.pdf",
    "10.17813/1086-671x-26-1-87":
        "Fontes/05_Bibliografia-teorica/"
        "ELLEFSEN_Unintended-consequences-of-escalated-repression_Mobilization-26-1_2021.pdf",
    "10.17813/1086-671x-30-4-387":
        "Fontes/05_Bibliografia-teorica/"
        "CASTRO_Deterrence-or-defiance_Mobilization-30-4_2025.pdf",
    # ACRESCENTADA EM 27/11/2026, pela remedicao de acesso da camada A (secao 14
    # do documento 16). O cache de 13/10 dava esta peca como `closed`; a consulta
    # ao vivo devolveu `green`, com postprint no repositorio IRUA da Universidade
    # de Antuerpia. E a UNICA das 24 nao lidas que melhorou de acesso -- tres
    # pioraram. Serve a PT-07 pelo uso declarado na triagem.
    #
    # E ESTE DICIONARIO E A LICAO DA ENTRADA: ele e escrito a mao e o script NAO
    # varre Fontes/, de modo que por uns minutos o arquivo esteve no corpus e a
    # camada A seguia contando a peca como PENDENTE e FECHADO. O autoteste
    # confere que o caminho existe e que o DOI pertence a camada A, mas nao
    # confere o inverso -- que arquivo presente em Fontes/ esteja declarado aqui.
    "10.1080/14742837.2020.1770071":
        "Fontes/05_Bibliografia-teorica/"
        "DE-VYDT-KETELAARS_Linking-consensus-to-action_"
        "Social-Movement-Studies-20-4_2020_postprint.pdf",
    # ACRESCENTADA EM 11/12/2026: a edição de 2013 de Beach e Pedersen, entregue pelo
    # pesquisador em 21/10. A 2.ª edição, de 2019 (DOI 10.3998/mpub.10072208), é o
    # mesmo livro e não é citada. CORPUS aqui diz que o arquivo está em Fontes/.
    "10.3998/mpub.2556282":
        "Fontes/05_Bibliografia-teorica/"
        "BEACH-PEDERSEN_Process-Tracing-Methods_Michigan-2013.pdf",
    # ACRESCENTADA EM 11/12/2026: a obra de 2016, que NAO e a edicao de 2013
    # (outro livro, mesma autoria e editora). Entregue pelo pesquisador na raiz
    # do projeto e lida em partes na mesma data.
    "10.3998/mpub.6576809":
        "Fontes/05_Bibliografia-teorica/"
        "BEACH-PEDERSEN_Causal-Case-Study-Methods_Michigan-2016.pdf",
}

# =============================================================================
# O ESTADO DE LEITURA — e por que ele é gerado, não digitado
# =============================================================================
# A regra de 25/09/2026: peça escrita à mão que reproduz número do codebook
# envelhece. A tarefa 17 da "Ordem de ataque" trazia "os 43 da camada A, 6
# lidos, ~26 atrás de muro" — três números à mão, e o terceiro não fechava a
# soma. Aqui eles passam a sair da execução.
#
# FICHA: item com ficha da PRIMEIRA leva (01/09/2026), em
# `docs/analise/08_BIBLIOGRAFIA-METODOLOGICA.md` §1. Ficha é o padrão do
# projeto para "verificado"; nem toda ficha é leitura integral.
FICHAS = {
    "10.3998/mpub.2556282": "ficha 1 — Beach & Pedersen, edição do corpus (2013), citada desde 11/12/2026",
    "10.3998/mpub.6576809": "ficha 1B — Beach & Pedersen, Causal Case Study Methods (2016), obra distinta da de 2013; lida em partes em 11/12/2026",
    "10.1086/392759": "ficha 2 — Machamer, Darden & Craver",
    "10.1177/0267323112441007": "ficha 3 — Cammaerts",
    "10.1086/378395": "ficha 4 — Almeida",
    "10.1080/14742837.2014.947253": "ficha 5 — Motta, Renata",
    "10.17813/maiq.10.1.t5767064661w2u34": "ficha 6 — Koopmans",
    "10.1080/09636412.2015.1036624": "ficha 9 — Waldner",
}

# LIDO NA FONTE: obra aberta e lida, com onde e quando. É o passo 3.
#
# TERCEIRO CAMPO ACRESCENTADO EM 08/10/2026, e fecha um buraco que enganou o
# próprio projeto: **`LIDO` não implicava arquivo no corpus.** A peça de Castañeda
# e Jenks constava aqui como "MDPI, integral" desde 30/09 e o PDF não estava em
# `Fontes/` — tinha sido lida on-line. Sem arquivo local, `conferir_paginas.py`
# não confere página nenhuma, de modo que o estado prometia âncora que não
# existia. O terceiro campo é o caminho no corpus, ou None quando a leitura foi
# on-line; `main()` conta e nomeia os lidos sem arquivo.
LIDOS = {
    # ARQUIVADAS EM 08/10/2026, por decisão do pesquisador. As três estavam lidas
    # desde 30/09 SEM arquivo no corpus, e por isso não podiam ancorar página.
    # Rotas, porque cada uma exigiu uma: Collier saiu da página do DEPARTAMENTO DO
    # AUTOR em Berkeley, porque a Cambridge Core devolve 429 a cliente que não é
    # navegador (o PDF é oferecido de graça, 0,13 MB, e o navegador real o alcança);
    # Mayntz saiu da API REST do MPG.PuRe, porque a página do item está atrás do
    # Anubis, o mesmo desafio de prova-de-trabalho da OpenEdition; González-Bailón
    # et al. saiu do PDF aberto da Nature, em uma chamada.
    "10.1017/s1049096511001429": (
        "30/09 on-line; 08/10 no corpus",
        "Berkeley (página do autor), integral, 8 p. — impressa = PDF + 822",
        "Fontes/05_Bibliografia-teorica/COLLIER_Understanding-process-tracing_PS-44-4_2011.pdf"),
    "10.1177/0048393103262552": (
        "30/09 on-line; 08/10 no corpus",
        "MPG.PuRe via API REST, integral, 23 p. — impressa = PDF + 236",
        "Fontes/05_Bibliografia-teorica/MAYNTZ_Mechanisms-in-the-analysis-of-social-macro-phenomena_PSS-34-2_2004.pdf"),
    "10.1038/srep00197": (
        "30/09 on-line; 08/10 no corpus",
        "PDF aberto da Nature, integral, 7 p. — SEM paginação impressa de fascículo; "
        "QUATRO autores, e o primeiro é González-Bailón",
        "Fontes/05_Bibliografia-teorica/GONZALEZ-BAILON-BORGE-HOLTHOEFER-RIVERO-MORENO_Dynamics-of-protest-recruitment-through-an-online-network_Scientific-Reports-1_2011.pdf"),
    "10.3390/socsci12040238": (
        "30/09 on-line; 08/10 no corpus",
        "MDPI, integral — entregue pelo pesquisador em 08/10 e arquivada; ancora PT-08",
        "Fontes/15_Comparado-6-de-janeiro/CASTANEDA-JENKS_January-6th-and-"
        "de-democratization_Social-Sciences-12-4_2023.pdf"),
    "10.1177/20563051231196879": (
        "08/10",
        "SAGE, integral — entregue pelo pesquisador; ancora PT-08. Três autores",
        "Fontes/15_Comparado-6-de-janeiro/CHEN-LUKITO-KOO_Comparing-the-StopTheSteal-"
        "movement-across-platforms_Social-Media-and-Society-9-3_2023.pdf"),
    "10.1017/CBO9780511805431": (
        "30/09", "corpus, trechos definidores + índice",
        "Fontes/05_Bibliografia-teorica/McADAM-TARROW-TILLY_Dynamics-of-Contention_"
        "Cambridge-2001.pdf"),
    "10.1002/9780470674871.wbespm127": (
        "30/09", "corpus, integral",
        "Fontes/05_Bibliografia-teorica/SNOW-DELLA-PORTA-KLANDERMANS-McADAM_"
        "Wiley-Blackwell-Encyclopedia-of-Social-and-Political-Movements_2013.pdf"),
    # ACHADA EM 13/10/2026 PELO CAMPO `locations` DA API DO OpenAlex, que lista
    # TODOS os depositos e nao so o melhor. Este script guardava do OpenAlex
    # apenas o best_oa_location, e por isso o deposito de Amsterdam nunca havia
    # aparecido: a rota do editor (Wiley, declarada OURO) devolve 403, e a rota
    # que serve o arquivo esta em outro campo. Foi assim que Mayntz apareceu no
    # MPG.PuRe em 08/10, e vale para os pendentes que ainda tenham deposito.
    # QUATRO divergencias que so a abertura do arquivo mostrou: sao TRES autores
    # e a planilha nomeava zero; o volume e a 2a edicao, de 2019, pp. 392-410, e
    # a triagem registrou 2018; o OpenAlex chama o deposito de submittedVersion e
    # a folha de capa diz FINAL PUBLISHED VERSION; e a licenca e a do art. 25fa
    # da lei holandesa (emenda Taverne), nao CC -- uso pessoal permitido,
    # redistribuicao vedada, de modo que a peca e RESERVADA no manifesto.
    "10.1002/9781119168577.ch22": (
        "13/10",
        "UvA-DARE (Pure) via campo `locations`, integral, 20 p. — impressa = "
        "PDF + 390; TRES autores (Snow, Vliegenthart e Ketelaars); 2a ed. de "
        "2019, pp. 392-410; licenca Taverne, nao CC",
        "Fontes/05_Bibliografia-teorica/SNOW-VLIEGENTHART-KETELAARS_"
        "The-framing-perspective-on-social-movements_Wiley-Blackwell-Companion-2ed_2019.pdf"),
    # OS OITO DA MOBILIZATION, lidos em 28/10/2026 no dia em que chegaram.
    # **O OFFSET DE CADA UM FOI CONFERIDO FOLHA A FOLHA**, procurando o
    # numero impresso na borda de CADA folha -- nao derivado da primeira
    # pagina, que e o atalho que deriva em sete faixas quando a peca tem
    # material editorial. Tres folhas do lote nao trazem o numero na borda,
    # e a causa de cada uma esta medida e escrita no campo do meio.
    "10.17813/maiq.14.3.kx87723664558jm4": (
        "28/10",
        "integral, 20 p. — impressa = PDF + 336",
        "Fontes/05_Bibliografia-teorica/"
        "BROER-DUYVENDAK_Discursive-opportunities-feeling-rules_Mobilization-14-3_2009.pdf"),
    "10.17813/maiq.15.1.86260543m3110705": (
        "28/10",
        "integral, 20 p. — impressa = PDF + 24",
        "Fontes/05_Bibliografia-teorica/"
        "JUNG_Disentangling-protest-cycles_Mobilization-15-1_2010.pdf"),
    "10.17813/maiq.16.1.74v41g7nl3722775": (
        "28/10",
        "integral, 19 p. — impressa = PDF + 24",
        "Fontes/05_Bibliografia-teorica/"
        "BEISSINGER_Mechanisms-of-Maidan_Mobilization-16-1_2011.pdf"),
    "10.17813/maiq.17.1.u7rw348t8200174h": (
        "28/10",
        "integral, 20 p. — impressa = PDF + 6",
        "Fontes/05_Bibliografia-teorica/"
        "ALIMI-BOSI-DEMETRIOU_Relational-dynamics-processes-of-radicalization_Mobilization-17-1_2012.pdf"),
    "10.17813/maiq.19.1.x74278226830m69l": (
        "28/10",
        "integral, 24 folhas e o ARTIGO tem 23 — impressa = PDF + 22; a linha de copyright diz 23-45 e a folha 24 e anuncio da editora",
        "Fontes/05_Bibliografia-teorica/"
        "SNOW-BENFORD-McCAMMON-HEWITT-FITZGERALD_Framing-perspective-25-anos_Mobilization-19-1_2014.pdf"),
    "10.17813/1086-671x-24-3-251": (
        "28/10",
        "integral, 23 p. — impressa = PDF + 250; a folha 17 e figura de pagina inteira e nao traz o numero na borda",
        "Fontes/05_Bibliografia-teorica/"
        "KRIESI-HUTTER-BOJAR_Contentious-episode-analysis_Mobilization-24-3_2019.pdf"),
    "10.17813/1086-671x-26-1-87": (
        "28/10",
        "integral, 22 p. — impressa = PDF + 86; o arquivo traz MARCA DE DOWNLOAD nas 22 folhas, que entra na camada de texto",
        "Fontes/05_Bibliografia-teorica/"
        "ELLEFSEN_Unintended-consequences-of-escalated-repression_Mobilization-26-1_2021.pdf"),
    "10.17813/1086-671x-30-4-387": (
        "28/10",
        "integral, 22 p. — impressa = PDF + 386; chegou em DUAS copias e entrou a sem marca de download",
        "Fontes/05_Bibliografia-teorica/"
        "CASTRO_Deterrence-or-defiance_Mobilization-30-4_2025.pdf"),
    # A DÉCIMA SÉTIMA, e a única das 24 não lidas que MELHOROU de acesso entre
    # o cache de 13/10/2026 e a remedição de 27/11. **NÃO HÁ OFFSET A
    # DECLARAR**, e é a sexta variante da armadilha de numeração: são TRÊS
    # paginações e a do próprio depósito está errada — 29 folhas sem número
    # impresso no corpo, `p. 1-20` na capa do IRUA (da publicação antecipada) e
    # 439-458 na publicada. **Nada daqui pode ser citado por página**, e por
    # isso o segundo campo cita FOLHA do PDF.
    "10.1080/14742837.2020.1770071": (
        "27/11 parcial; 02/12 integral",
        "integral, 29 folhas — SEM PAGINA IMPRESSA, cite por folha; tres paginacoes e a do deposito esta errada",
        "Fontes/05_Bibliografia-teorica/"
        "DE-VYDT-KETELAARS_Linking-consensus-to-action_"
        "Social-Movement-Studies-20-4_2020_postprint.pdf"),
    # ACRESCENTADAS EM 07/12/2026, a pedido do pesquisador, que baixou as duas
    # abertas e as enviou. Lidas integralmente, com paginação impressa
    # conferida na primeira página. NENHUM registro do codebook as cita hoje:
    # a leitura fecha o estado da camada A, não ancora afirmação.
    "10.1177/1065912920919494": (
        "07/12",
        "integral, 12 p. — impressa = PDF + 0; artigo de Sullivan sobre repressão "
        "de protesto e capacidade estatal subnacional, com dados do México em 2005",
        "Fontes/05_Bibliografia-teorica/"
        "SULLIVAN_Subnational-state-capacity-repression-protest.pdf"),
    "10.1177/2056305118764431": (
        "07/12",
        "integral, 11 p. — impressa = PDF + 0; artigo de Ekman sobre a mobilização "
        "antirrefugiados do Soldiers of Odin nas redes sociais e na imprensa",
        "Fontes/05_Bibliografia-teorica/"
        "EKMAN_Anti-refugee-mobilization-social-media.pdf"),
    "10.1111/socf.12442": (
        "07/12",
        "integral, 26 p. (PDF); paginação impressa NÃO conferida, cite por folha. Alimi e Maney (2018), Sociological Forum; eventos-foco na cobertura de imprensa do conflito israelo-palestino",
        "Fontes/Artigos/12 alimi2018.pdf"),
    "10.1177/0049124112437709": (
        "07/12",
        "integral, 29 p. (PDF); paginação impressa NÃO conferida, cite por folha. Mahoney (2012), Sociological Methods & Research; lógica dos testes de process tracing",
        "Fontes/Artigos/12 mahoney2012.pdf"),
    "10.1177/0010414009331724": (
        "07/12",
        "integral, 24 p. (PDF); paginação impressa NÃO conferida, cite por folha. Falleti e Lynch (2009), Comparative Political Studies; contexto e mecanismos causais",
        "Fontes/Artigos/5 falleti2009.pdf"),
    "10.1017/s0020818309090146": (
        "07/12",
        "integral, 34 p. (PDF); paginação impressa NÃO conferida, cite por folha. Weyland (2009), International Organization; difusão da revolução de 1848",
        "Fontes/Artigos/7 weyland2009.pdf"),
    "10.1108/s0163-786x(2010)0000030006": (
        "07/12",
        "integral, 42 p. (PDF); paginação impressa NÃO conferida, cite por folha. Earl e Soule (2010), Research in Social Movements, Conflicts and Change; efeito da presença e da ação policial",
        "Fontes/Artigos/8 earl2010.pdf"),
    "10.1093/sf/44.3.327": (
        "07/12",
        "integral, 15 p. (PDF); paginação impressa NÃO conferida, cite por folha. Zald e Ash (1966), Social Forces; crescimento, decadência e mudança de organizações de movimento",
        "Fontes/Artigos/9 zald1966.pdf"),
    "10.1111/1467-9558.00161": (
        "07/12",
        "integral, 8 p. (PDF); paginação impressa NÃO conferida, cite por folha. Tilly (2002), Sociological Theory; catálogos de eventos como teorias",
        "Fontes/Artigos/tilly2002.pdf"),
    "10.1017/cbo9780511803123": (
        "07/12",
        "integral, 279 p. (PDF); paginação impressa NÃO conferida, cite por folha. Gerring (2007), Case Study Research, livro inteiro (279 p.)",
        "Fontes/Artigos/3 Case-Study-Research.pdf"),
    "10.2307/2096308": (
        "07/12",
        "integral, 18 p. (PDF); paginação impressa NÃO conferida, cite por folha. Diani (1996), American Sociological Review; enquadramento de mobilização e oportunidades políticas no populismo regional italiano",
        "Fontes/Artigos/1 Linking Mobilization Frames and Political Opportunities Insights from Regional Populism in Italy.pdf"),
    "10.1146/annurev.soc.26.1.611": (
        "07/12",
        "integral, 31 p. (PDF); paginação impressa NÃO conferida, cite por folha. Benford e Snow (2000), Annual Review of Sociology; balanço do enquadramento em movimentos sociais",
        "Fontes/Artigos/2 Framing Processes and Social Movements An Overview and Assessment.pdf"),
    "10.1177/14614448221098360": (
        "07/12",
        "integral, 17 p. (PDF); paginação impressa NÃO conferida, cite por folha. Zhang e Davis (2022), New Media & Society; quadro conceitual de e-extremismo na extrema direita online",
        "Fontes/Artigos/E-extremism-A-conceptual-framework-for-studying-the-online-far-right.pdf"),
    # TRES DA TAREFA 17, DECLARADOS EM 07/12/2026. Dois integrais; do volume de Diani
    # so o capitulo 8 foi lido, e a declaracao diz isso (LIDO_PARCIAL em estado_de_leitura.json).
    "10.1017/cbo9780511804366": (
        "07/12",
        "integral, 254 p. (PDF); paginação impressa NÃO conferida, cite por folha. Tilly (2008), Contentious Performances, livro inteiro (254 p.)",
        "Fontes/Artigos/tilly2008.pdf"),
    "10.23943/princeton/9780691149707.001.0001": (
        "07/12",
        "integral, 241 p. (PDF); paginação impressa NÃO conferida, cite por folha. Goertz e Mahoney (2012), A Tale of Two Cultures, livro inteiro (241 p.). É o LIVRO de 2012, não o artigo homônimo de 2006 (10.1093/pan/mpj017)",
        "Fontes/Artigos/goertz2012.pdf"),
    "10.1093/0199251789.003.0008": (
        "07/12",
        "capítulo 8 integral, folhas 194-224 de 369 (PDF), impressa = PDF - 21 (pp. 173-203; offset medido em 15 folhas), paginação impressa NÃO conferida, cite por folha. Oliver e Myers (2003), 'Networks, Diffusion, and Cycles of Collective Action', em Diani e McAdam (eds.), Social Movements and Networks. NÃO LIDAS as demais partes do volume (369 p.)",
        "Fontes/Artigos/diani2003.pdf"),
    # ACRESCENTADOS EM 11/12/2026: entregues pelo pesquisador na raiz e lidos
    # integralmente no mesmo dia. A folha n do PDF de Almeida é a página n+344.
    "10.1086/378395": (
        "11/12 entregue pelo pesquisador na raiz; movido para Fontes/05 no mesmo dia",
        "AJS, integral, 56 p. (PDF); impressa = PDF + 344 (folhas 345-400), conferido nas folhas 1 e 2",
        "Fontes/05_Bibliografia-teorica/ALMEIDA_Opportunity-organizations-threat-induced-contention_American-Journal-of-Sociology-109-2_2003.pdf"),
    "10.1080/14742837.2014.947253": (
        "11/12 entregue pelo pesquisador na raiz; movido para Fontes/05 no mesmo dia",
        "Taylor & Francis, integral, 22 folhas (PDF), referências inclusas; versão on-line, com paginação própria de 1 a 20 (folha = página + 2); ano 2014 pelo próprio PDF ('Published online: 13 Aug 2014' e 'To cite this article: (2014)', folha 1); o fascículo 14(5) é de 2015 pelo registro do DOI, não pelo documento; cite por folha do PDF",
        "Fontes/05_Bibliografia-teorica/MOTTA_Transnational-discursive-opportunities-GMOs_Social-Movement-Studies-14-5_2015.pdf"),
    "10.1177/0267323112441007": (
        "11/12 entregue pelo pesquisador na raiz; movido para Fontes/05 no mesmo dia",
        "EJC, integral, 19 folhas (PDF): a folha 1 traz só o bloco de endereços da SAGE, sem texto do artigo; artigo nas folhas 2 a 19 = pp. 117-134; impressa = folha + 115, conferido nas folhas 2 e 19",
        "Fontes/05_Bibliografia-teorica/CAMMAERTS_Protest-logics-mediation-opportunity-structure_European-Journal-of-Communication-27-2_2012.pdf"),
    "10.17813/maiq.10.1.t5767064661w2u34": (
        "11/12 entregue pelo pesquisador na raiz; movido para Fontes/05 no mesmo dia",
        "Mobilization, integral, 17 folhas (PDF), pp. 19-35 (corpo 19-33, notas 34, referências 35); impressa = folha + 18, conferido nas folhas 1, 2 e 17",
        "Fontes/05_Bibliografia-teorica/KOOPMANS_Missing-link-structure-agency_Mobilization-10-1_2005.pdf"),
    "10.1086/392759": (
        "11/12 entregue pelo pesquisador na raiz; movido para Fontes/05 no mesmo dia",
        "Philosophy of Science, integral, 25 folhas (PDF), pp. 1-25; impressa = folha, conferido nas folhas 1, 2 e 25. Carimbo de download de 15/11/2016 em cada folha, sem o endereço, que não se reproduz",
        "Fontes/05_Bibliografia-teorica/MACHAMER-DARDEN-CRAVER_Thinking-about-mechanisms_Philosophy-of-Science-67-1_2000.pdf"),
    "10.1080/09636412.2015.1036624": (
        "11/12 entregue pelo pesquisador na raiz; movido para Fontes/05 no mesmo dia",
        "Security Studies, integral, 13 folhas (PDF): a folha 1 é a capa de download da Taylor & Francis; artigo nas folhas 2 a 13 = pp. 239-250; impressa = folha + 237, conferido nas folhas 2 e 13",
        "Fontes/05_Bibliografia-teorica/WALDNER_Process-tracing-qualitative-causal-inference_Security-Studies-24-2_2015.pdf"),
}

# Impedimento declarado, para a conta não sugerir que só falta querer.
IMPEDIDOS = {
    "10.1017/CBO9780511813245": "varredura sem camada de texto, 2 págs. por folha",
    "10.1086/226464": "referência sem arquivo coletado",
    "10.1002/9780470674871.wbespm127.pub2": "revisão de 2022; não está no volume de 2013",
}


def normalizar(t):
    """Título comparável entre acervos: sem acento, sem pontuação, sem caixa.

    Os acervos divergem em pontuação e em hífen (o CrossRef devolve U+2010 onde
    o OpenAlex devolve U+002D), em itálico marcado com tag, e em travessão de
    subtítulo. Comparar cadeia crua produziria divergência em quase todo item e
    a checagem perderia o sentido."""
    t = unicodedata.normalize("NFKD", t or "")
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = re.sub(r"<[^>]+>", " ", t)
    t = re.sub(r"[^0-9a-zA-Z ]+", " ", t)
    return re.sub(r"\s+", " ", t).strip().lower()


def cache_lido(linhas=None):
    """Lê o cache append-only e devolve um registro por DOI.

    A ÚLTIMA LINHA VENCE, e desde 27/11/2026 isso é contrato e não acidente do
    laço: a reconciliação do cache **acrescenta** linhas novas em vez de
    sobrescrever as velhas, porque o arquivo é **o registro datado da
    consulta** — apagar a linha de 13/10/2026 tiraria justamente o que permite
    dizer *o que mudou*. O autoteste prova o contrato com duas linhas para o
    mesmo DOI.

    **Linha sem o campo `medido_em` é da leva de 13/10/2026**, quando o cache
    não datava nada. O campo entrou por adição em 27/11/2026, e a ausência dele
    passou a significar uma data em vez de significar nada.

    `linhas` existe para a prova negativa: aceita um iterável de texto em vez
    do arquivo."""
    if linhas is None:
        if not CACHE.exists():
            return {}
        with io.open(CACHE, encoding="utf-8") as f:
            linhas = list(f)
    guardado = {}
    for linha in linhas:
        linha = linha.strip()
        if linha:
            reg = json.loads(linha)
            guardado[reg["doi_consultado"]] = reg
    return guardado


def consultar(doi):
    """Devolve o registro do OpenAlex, ou um dicionário de ausência."""
    req = urllib.request.Request(API + urllib.parse.quote(doi, safe="/:."),
                                 headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            w = json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return {"doi_consultado": doi, "achado": False}
        raise
    oa = w.get("open_access") or {}
    melhor = w.get("best_oa_location") or {}
    return {
        "doi_consultado": doi,
        "achado": True,
        "titulo": w.get("title") or "",
        "tipo": w.get("type") or "",
        "ano": w.get("publication_year"),
        "is_oa": bool(oa.get("is_oa")),
        "oa_status": oa.get("oa_status") or "",
        "pdf_url": melhor.get("pdf_url") or "",
        "landing": melhor.get("landing_page_url") or "",
        "licenca": melhor.get("license") or "",
        "versao": melhor.get("version") or "",
        "citado_por": w.get("cited_by_count"),
    }


def estado(doi):
    """Em que pé está a leitura deste item. Exclusivo e exaustivo, nesta ordem.

    LIDO vence FICHA porque leitura integral supera conferência de metadado;
    IMPEDIDO só se aplica a quem não foi lido nem tem ficha."""
    if doi in LIDOS:
        return "LIDO"
    if doi in FICHAS:
        return "FICHA"
    if doi in IMPEDIDOS:
        return "IMPEDIDO"
    return "PENDENTE"


def arquivo_declarado(doi):
    """O arquivo que as declarações dão a esta peça, se existir em disco.

    Olha `NO_CORPUS` e também o caminho que `LIDOS` carrega. Nasceu em
    27/11/2026 de um defeito MEDIDO: `rota()` lia só `NO_CORPUS`, e **cinco
    peças tinham arquivo em `Fontes/`, os cinco arquivos existiam, e o script as
    classificava como ABERTO (3) e VITRINE (2)** — porque faltavam naquele
    dicionário. O comentário de `NO_CORPUS` já declarava a regra desde que ele
    nasceu: *"declarar CORPUS aqui diz o que é verdade hoje — o arquivo está em
    Fontes/"*. As cinco eram omissão, não desenho.

    A cifra que isso corrompia é publicada: `legíveis hoje` soma CORPUS e
    ABERTO, e as **duas** que caíam em VITRINE têm arquivo e são legíveis. Ela
    dizia **19 de 43** e passa a dizer **21**.

    O conserto é derivar em vez de pedir uma segunda declaração à mão: peça com
    arquivo no corpus é CORPUS **porque o arquivo está lá**, e não porque alguém
    lembrou de escrevê-la em dois lugares."""
    for fonte in (NO_CORPUS.get(doi), _caminho_de_lidos(doi)):
        if fonte and (RAIZ / fonte).exists():
            return fonte
    return None


def _caminho_de_lidos(doi):
    """O caminho que `LIDOS` carrega, ou `None` se a peça foi lida on-line."""
    v = LIDOS.get(doi)
    if v is None:
        return None
    partes = v if isinstance(v, (tuple, list)) else (v,)
    for x in partes:
        if isinstance(x, str) and x.startswith("Fontes/"):
            return x
    return None


# ponytail: a checagem de depósito que devolve só capa (DEPOSITO_VAZIO) saiu em 11/12/2026:
# Cammaerts (2012) entrou no corpus, e rota() devolve CORPUS antes de chegar a ABERTO.
# → skipped: a checagem de capa; add when outro depósito devolver só a capa (docs/analise/16, §14.4).
def rota(linha, reg):
    """Classifica o item numa das quatro rotas. Ver o cabeçalho."""
    if arquivo_declarado(linha["doi"]):
        return "CORPUS"
    if not reg.get("achado"):
        return "FECHADO"
    if reg["pdf_url"]:
        return "ABERTO"
    if reg["is_oa"]:
        return "VITRINE"
    return "FECHADO"


def carregar():
    return [r for r in corpus.triagem() if r["camada"] == "A"]


# =============================================================================
# A GUARDA DA DIREÇÃO INVERSA — nasceu em 27/11/2026
# =============================================================================
# O QUE ACONTECEU, e é por isso que ela existe. Em 27/11/2026 uma peça da camada
# A entrou no corpus — DE VYDT e KETELAARS (2020), achada numa remedição de
# acesso. O arquivo foi para `Fontes/05_Bibliografia-teorica/`, o manifesto o
# contou, a linha de base do corpus se moveu, o ciclo fechou verde — e este
# script seguiu classificando a peça como `FECHADO`, porque `NO_CORPUS` é
# dicionário escrito à mão e o script NÃO VARRE `Fontes/`.
#
# As guardas que já existiam vão numa direção só: o `autoteste` confere que todo
# caminho DECLARADO existe em disco, e que todo DOI declarado PERTENCE à camada
# A. Nenhuma conferia o inverso — arquivo presente e peça não declarada. Lista à
# mão dentro de gerador parece gerada, e esta parecia.
#
# O QUE ESTA GUARDA NÃO FAZ, e a razão está medida. Não existe derivação sólida
# de "este arquivo de `Fontes/` é peça da camada A": o nome do arquivo não traz
# DOI, e o manifesto não serve — medido em 27/11/2026, 1 das 90 linhas de
# `Fontes/MANIFESTO-CORPUS.csv` contém DOI, porque a coluna `procedencia`
# carrega a ORIGEM e não a nota com a referência. Uma guarda que afirmasse saber
# qual arquivo é da camada A estaria inventando o predicado.
#
# ENTÃO ELA É DO TIPO QUE ESTA CASA JÁ USA: linha de base medida que REPROVA.
# Vigia os diretórios onde material da camada A de fato aterra — derivados das
# próprias declarações, não digitados — e reprova quando a contagem de arquivos
# de qualquer um deles muda. A mensagem faz a pergunta que passou: este arquivo
# novo é peça da camada A? Se for, declare-o; se não for, mova a linha com a
# razão escrita.
#
# E ELA FECHA O BURACO DO DIRETÓRIO NOVO: o autoteste exige que o conjunto de
# diretórios derivado das declarações seja EXATAMENTE o conjunto de chaves da
# linha de base. Peça declarada num diretório novo derruba o autoteste até que a
# base o inclua, de modo que a vigilância não pode ficar atrás das declarações.
# A LINHA DE BASE CARREGA IDENTIDADE, E NAO CONTAGEM, e a razao foi medida na
# primeira versao desta guarda, no mesmo dia: com contagem, a mensagem de falha
# nao consegue NOMEAR o arquivo que apareceu. Ela listava os onze arquivos do
# diretorio que as declaracoes nao nomeiam -- as oito sinteses `.docx`, os dois
# livros de metodo e o injetado -- e o novo ficava no meio do ruido. Com a lista,
# a falha diz exatamente o que apareceu e o que saiu, A CONTAGEM PASSA A SER
# DERIVADA dela (nao ha segundo numero para envelhecer), e o limite que eu havia
# declarado desaparece: TROCA de arquivo tambem reprova, porque identidade ve o
# que contagem nao ve.
#
# Medida em 27/11/2026, arquivo de verdade e sem os LEIA-ME. Esta lista NAO
# classifica nada -- nao diz quais sao da camada A --, ela so registra o que
# havia no disco quando a guarda nasceu. E por isso que mover a linha exige
# escrever a razao, como a da checagem 6.
BASE_ARQUIVOS_POR_DIRETORIO = {
    "Fontes/05_Bibliografia-teorica": (
        "ALIMI-BOSI-DEMETRIOU_Relational-dynamics-processes-of-radicalization_Mobilization-17-1_2012.pdf",
        # ACRESCENTADO EM 11/12/2026: ALMEIDA (2003) e MOTTA (2014), entregues pelo
        # pesquisador na raiz e lidos integralmente; declarados em LIDOS na mesma data.
        "ALMEIDA_Opportunity-organizations-threat-induced-contention_American-Journal-of-Sociology-109-2_2003.pdf",
        # ACRESCENTADO EM 11/12/2026: a obra de 2016, lida em partes na mesma data.
        "BEACH-PEDERSEN_Causal-Case-Study-Methods_Michigan-2016.pdf",
        "BEACH-PEDERSEN_Process-Tracing-Methods_Michigan-2013.pdf",
        "BEISSINGER_Mechanisms-of-Maidan_Mobilization-16-1_2011.pdf",
        "BROER-DUYVENDAK_Discursive-opportunities-feeling-rules_Mobilization-14-3_2009.pdf",
        "CASTRO_Deterrence-or-defiance_Mobilization-30-4_2025.pdf",
        "COLLIER_Understanding-process-tracing_PS-44-4_2011.pdf",
        "Causal_mechanisms_in_social_science_LeapSpace.docx",
        "DE-VYDT-KETELAARS_Linking-consensus-to-action_Social-Movement-Studies-20-4_2020_postprint.pdf",
        # ACRESCENTADO EM 07/12/2026: arquivos enviados pelo pesquisador, lidos e
        # declarados em LIDOS na mesma data (camada A, sem registro ancorado).
        "EKMAN_Anti-refugee-mobilization-social-media.pdf",
        "ELLEFSEN_Unintended-consequences-of-escalated-repression_Mobilization-26-1_2021.pdf",
        "Framing_process_and_alignment_LeapSpace.docx",
        "GONZALEZ-BAILON-BORGE-HOLTHOEFER-RIVERO-MORENO_Dynamics-of-protest-recruitment-through-an-online-network_Scientific-Reports-1_2011.pdf",
        "JUNG_Disentangling-protest-cycles_Mobilization-15-1_2010.pdf",
        "KRIESI-HUTTER-BOJAR_Contentious-episode-analysis_Mobilization-24-3_2019.pdf",
        "Livro_Process tracing.pdf",
        # ACRESCENTADO EM 13/12/2026: MEYER e STAGGENBORG (1996), entregue pelo pesquisador
        # por envio de PDF do JSTOR. Peca de referencial, NAO e item da camada A nem ancora
        # registro; sustenta o conceito de contramovimento ("Movements, Countermovements").
        "MEYER-STAGGENBORG_Movements-countermovements-political-opportunity_AJS-101-6_1996.pdf",
        "MAYNTZ_Mechanisms-in-the-analysis-of-social-macro-phenomena_PSS-34-2_2004.pdf",
        "MOTTA_Transnational-discursive-opportunities-GMOs_Social-Movement-Studies-14-5_2015.pdf",
        "McADAM-TARROW-TILLY_Dynamics-of-Contention_Cambridge-2001.pdf",
        "Mobilization_structures_LeapSpace.docx",
        "Political_Process_by_Charles_Tilly_LeapSpace.docx",
        "Political_and_discursive_opportunities_LeapSpace.docx",
        "Process_tracing_LeapSpace.docx",
        "Protest_cycle_LeapSpace.docx",
        "SNOW-BENFORD-McCAMMON-HEWITT-FITZGERALD_Framing-perspective-25-anos_Mobilization-19-1_2014.pdf",
        "SNOW-DELLA-PORTA-KLANDERMANS-McADAM_Wiley-Blackwell-Encyclopedia-of-Social-and-Political-Movements_2013.pdf",
        "SNOW-VLIEGENTHART-KETELAARS_The-framing-perspective-on-social-movements_Wiley-Blackwell-Companion-2ed_2019.pdf",
        "SULLIVAN_Subnational-state-capacity-repression-protest.pdf",
        "TARROW_O-poder-em-movimento_Vozes-2009.pdf",
        "process-tracing-research-designs-a-practical-guide.pdf",
        # ACRESCENTADOS EM 11/12/2026: entregues pelo pesquisador na raiz e lidos
        # integralmente no mesmo dia; declarados em LIDOS.
        "CAMMAERTS_Protest-logics-mediation-opportunity-structure_European-Journal-of-Communication-27-2_2012.pdf",
        "KOOPMANS_Missing-link-structure-agency_Mobilization-10-1_2005.pdf",
        "MACHAMER-DARDEN-CRAVER_Thinking-about-mechanisms_Philosophy-of-Science-67-1_2000.pdf",
        "WALDNER_Process-tracing-qualitative-causal-inference_Security-Studies-24-2_2015.pdf",
    ),
    "Fontes/15_Comparado-6-de-janeiro": (
        "CASTANEDA-JENKS_January-6th-and-de-democratization_Social-Sciences-12-4_2023.pdf",
        "CHEN-LUKITO-KOO_Comparing-the-StopTheSteal-movement-across-platforms_Social-Media-and-Society-9-3_2023.pdf",
    ),
    # ACRESCENTADO EM 07/12/2026: a pasta Artigos. Onze lidos integralmente; e tres da Tarefa 17, dois integrais e o volume de Diani, do qual so o capitulo 8 foi lido.
    "Fontes/Artigos": (
        "12 alimi2018.pdf",
        "12 mahoney2012.pdf",
        "5 falleti2009.pdf",
        "7 weyland2009.pdf",
        "8 earl2010.pdf",
        "9 zald1966.pdf",
        "tilly2002.pdf",
        "3 Case-Study-Research.pdf",
        "1 Linking Mobilization Frames and Political Opportunities Insights from Regional Populism in Italy.pdf",
        "2 Framing Processes and Social Movements An Overview and Assessment.pdf",
        "E-extremism-A-conceptual-framework-for-studying-the-online-far-right.pdf",
        "tilly2008.pdf",
        "goertz2012.pdf",
        "diani2003.pdf",
    ),
}


def caminhos_declarados():
    """Todo caminho de `Fontes/` que as declarações da camada A nomeiam.

    `NO_CORPUS` guarda o caminho como texto. `LIDOS` guarda tupla, e o caminho
    pode ser `None` — peça lida só on-line, que é a distinção que este script
    existe para fazer. `IMPEDIDOS` e `FICHAS` não nomeiam arquivo."""
    achados = set()
    for v in NO_CORPUS.values():
        if isinstance(v, str) and v.startswith("Fontes/"):
            achados.add(v)
    for doi in LIDOS:
        c = _caminho_de_lidos(doi)
        if c:
            achados.add(c)
    return achados


# =============================================================================
# A GUARDA IRMÃ, do lado de LIDOS — nasceu em 27/11/2026, a pedido do pesquisador
# =============================================================================
# A guarda de cima vigia o DISCO: arquivo que apareceu num diretório da camada A.
# Esta vigia a DECLARAÇÃO: peça declarada LIDA cujo arquivo não está no corpus.
#
# POR QUE ELA NÃO PODE SER SIMÉTRICA. `LIDO` sem arquivo é caso LEGÍTIMO neste
# projeto, e está escrito no cabeçalho de `LIDOS`: a peça de Castañeda foi lida
# **on-line**, e leitura on-line não ancora página, porque `conferir_paginas.py`
# abre o PDF do corpus. Uma guarda que reprovasse toda peça lida sem arquivo
# reprovaria o caso certo.
#
# ENTÃO ELA NÃO DECIDE — EXIGE QUE O DESVIO SEJA DECLARADO. É o desenho da
# checagem 9 de `verificar_integridade.py`: a máquina não sabe distinguir
# "li on-line de propósito" de "esqueci de pôr o arquivo", e por isso pede que a
# primeira seja escrita aqui, com a razão. O que ela reprova é o SILÊNCIO.
#
# MEDIDO EM 27/11/2026, antes de escrever: as 16 peças de `LIDOS` são triplas,
# as 16 declaram caminho, os 16 arquivos existem, e **nenhuma foi lida só
# on-line**. A lista de exceções nasce VAZIA, e o autoteste prova que ela está
# vazia por medição e não por esquecimento.
LIDOS_SEM_ARQUIVO = {
    # doi: razão escrita de por que a peça lida não tem arquivo no corpus.
    # Vazio em 27/11/2026, medido. Quem acrescentar aqui está declarando que a
    # peça NÃO PODE ANCORAR PÁGINA, porque `conferir_paginas.py` abre o PDF.
}


def conferir_lidos_declarados():
    """A direção da declaração: peça lida cujo arquivo não está no corpus.

    Devolve lista de falhas em texto. Não decide se a leitura on-line é
    legítima: exige que ela esteja declarada em `LIDOS_SEM_ARQUIVO`."""
    falhas = []
    for doi in sorted(LIDOS):
        caminho = _caminho_de_lidos(doi)
        if caminho is None:
            if doi not in LIDOS_SEM_ARQUIVO:
                falhas.append(
                    "{} esta declarado LIDO e nao nomeia arquivo em Fontes/. "
                    "Se foi lido ON-LINE, declare em LIDOS_SEM_ARQUIVO com a "
                    "razao -- e saiba que ele NAO PODE ANCORAR PAGINA. Se o "
                    "arquivo existe, ponha o caminho na tupla de LIDOS".format(doi))
            continue
        if not (RAIZ / caminho).exists():
            falhas.append(
                "{} esta declarado LIDO com arquivo que NAO EXISTE: {}".format(
                    doi, caminho))
            continue
        # Caminho declarado nos dois lugares tem de ser o mesmo arquivo: dois
        # caminhos para um DOI e a forma que a divergencia toma aqui.
        if doi in NO_CORPUS and NO_CORPUS[doi] != caminho:
            falhas.append(
                "{} declara caminhos DIFERENTES em NO_CORPUS e LIDOS: {} vs "
                "{}".format(doi, NO_CORPUS[doi], caminho))
    # Excecao ociosa e excecao que ninguem confere -- a licao de 27/10/2026.
    for doi in sorted(LIDOS_SEM_ARQUIVO):
        if doi not in LIDOS:
            falhas.append(
                "{} esta em LIDOS_SEM_ARQUIVO e nao esta em LIDOS: excecao "
                "para peca que nao existe mais".format(doi))
        elif _caminho_de_lidos(doi):
            falhas.append(
                "{} esta em LIDOS_SEM_ARQUIVO e JA TEM arquivo declarado: "
                "retire a excecao, ela virou ociosa".format(doi))
    return falhas


def diretorios_da_camada_a():
    """Os diretórios que as declarações ocupam, DERIVADOS delas."""
    return {c.rsplit("/", 1)[0] for c in caminhos_declarados()}


def arquivos_do_diretorio(diretorio):
    """Os arquivos de verdade de um diretório do corpus, sem os LEIA-ME."""
    pasta = RAIZ / diretorio
    if not pasta.is_dir():
        return []
    return sorted(p.name for p in pasta.iterdir()
                  if p.is_file() and not p.name.upper().startswith("LEIA-ME"))


def conferir_corpus_declarado(base=None, achados_por_diretorio=None):
    """A direção inversa: arquivo que apareceu num diretório da camada A.

    Devolve lista de falhas em texto; vazia quer dizer que o CONJUNTO de
    arquivos de cada diretório vigiado é o mesmo da linha de base — identidade,
    não contagem, de modo que troca de arquivo também reprova.
    `achados_por_diretorio` existe para a prova negativa injetar um disco."""
    base = BASE_ARQUIVOS_POR_DIRETORIO if base is None else base
    declarados = {c.rsplit("/", 1)[-1] for c in caminhos_declarados()}
    falhas = []
    for diretorio, esperados in sorted(base.items()):
        if achados_por_diretorio is None:
            achados = arquivos_do_diretorio(diretorio)
        else:
            achados = achados_por_diretorio.get(diretorio, [])
        apareceram = sorted(set(achados) - set(esperados))
        sairam = sorted(set(esperados) - set(achados))
        if not apareceram and not sairam:
            continue
        partes = ["{} ({} arquivos; a linha de base de 27/11/2026 tem {})".format(
            diretorio, len(achados), len(esperados))]
        if apareceram:
            # So faz a pergunta de pertencimento sobre o que apareceu E nao esta
            # declarado: arquivo novo ja declarado nao e o caso que mordeu.
            novos_sem_declaracao = [n for n in apareceram if n not in declarados]
            partes.append("APARECEU: " + ", ".join(apareceram))
            if novos_sem_declaracao:
                partes.append(
                    "ESTE ARQUIVO E PECA DA CAMADA A? Se for, declare o DOI "
                    "dele em NO_CORPUS ou LIDOS -- hoje ele nao esta declarado "
                    "em nenhum dos dois ({}). Se nao for, acrescente-o a linha "
                    "de base com a razao escrita".format(
                        ", ".join(novos_sem_declaracao)))
            else:
                partes.append(
                    "ja esta declarado nas listas da camada A, entao basta "
                    "acrescenta-lo a linha de base com a razao escrita")
        if sairam:
            partes.append(
                "SAIU: " + ", ".join(sairam)
                + " -- arquivo que deixou o corpus tambem e mudanca, e se ele "
                  "estiver declarado em NO_CORPUS o autoteste reprova a parte")
        falhas.append(". ".join(partes))
    return falhas


def autoteste():
    assert normalizar("Opportunity Organizations and Threat‐Induced Contention") == \
        normalizar("Opportunity Organizations and Threat-Induced Contention"), \
        "o hifen tipografico tem de ser equiparado ao comum"
    assert normalizar("<i>Event</i> Catalogs, as Theories") == "event catalogs as theories"

    linhas = carregar()
    # A contagem nao e literal: sai da triagem. A conferencia exata da planilha e a
    # comparacao de bytes de conferir_planilha_camada_a.py.
    assert linhas, "a camada A esta vazia na triagem"

    for doi, caminho in NO_CORPUS.items():
        assert (RAIZ / caminho).exists(), "arquivo declarado no corpus nao existe: " + caminho
        assert any(r["doi"] == doi for r in linhas), "DOI de corpus fora da camada A: " + doi

    # Rota depende de PDF, não de `is_oa`: é a distinção que o script existe para fazer.
    assert rota({"doi": "x"}, {"achado": True, "is_oa": True, "pdf_url": ""}) == "VITRINE"
    assert rota({"doi": "x"}, {"achado": True, "is_oa": True, "pdf_url": "u"}) == "ABERTO"
    assert rota({"doi": "x"}, {"achado": False}) == "FECHADO"

    # Todo DOI declarado em FICHAS, LIDOS ou IMPEDIDOS tem de estar na camada A;
    # senão a conta de estado divide um universo que não é o dela.
    dois = {r["doi"] for r in linhas}
    for nome, d in (("FICHAS", FICHAS), ("LIDOS", LIDOS), ("IMPEDIDOS", IMPEDIDOS)):
        for doi in d:
            assert doi in dois, "{} declara DOI fora da camada A: {}".format(nome, doi)

    # Os três conjuntos não se sobrepõem onde importa: nenhum item lido pode
    # estar declarado como impedido.
    assert not (set(LIDOS) & set(IMPEDIDOS)), "item lido nao pode estar impedido"
    assert estado(next(iter(LIDOS))) == "LIDO"
    assert estado("10.1017/CBO9780511813245") == "IMPEDIDO"

    # ---------------------------------------------------------------------
    # A GUARDA DA DIRECAO INVERSA, e as provas negativas dela
    # ---------------------------------------------------------------------
    # A vigilancia nao pode ficar atras das declaracoes: se uma peca for
    # declarada num diretorio que a linha de base nao vigia, isto reprova
    # aqui, e nao em silencio na proxima execucao.
    derivados = diretorios_da_camada_a()
    assert derivados == set(BASE_ARQUIVOS_POR_DIRETORIO), (
        "os diretorios que as declaracoes ocupam mudaram: derivados {}, "
        "vigiados {}. Acrescente o diretorio a "
        "BASE_ARQUIVOS_POR_DIRETORIO com a contagem medida".format(
            sorted(derivados), sorted(BASE_ARQUIVOS_POR_DIRETORIO)))

    # Todo caminho declarado pertence a um diretorio vigiado -- caso contrario
    # a contagem compararia universos diferentes.
    for caminho in caminhos_declarados():
        assert caminho.rsplit("/", 1)[0] in BASE_ARQUIVOS_POR_DIRETORIO, \
            "caminho declarado fora de diretorio vigiado: " + caminho

    # Nenhum DOI distinto pode declarar o mesmo arquivo: seria erro de copia.
    _por_caminho = {}
    for _doi, _v in NO_CORPUS.items():
        _por_caminho.setdefault(_v, []).append(_doi)
    for _c, _dois_do_c in _por_caminho.items():
        assert len(_dois_do_c) == 1, \
            "dois DOIs declaram o mesmo arquivo: {} -> {}".format(_c, _dois_do_c)

    # Hoje ela tem de estar limpa.
    assert not conferir_corpus_declarado(), \
        "a guarda da direcao inversa reprova hoje: " + \
        " | ".join(conferir_corpus_declarado())

    # PROVA NEGATIVA 1 -- arquivo novo aparece num diretorio vigiado. E
    # exatamente o que aconteceu em 27/11/2026 e passou em silencio.
    _disco = {d: arquivos_do_diretorio(d) for d in BASE_ARQUIVOS_POR_DIRETORIO}
    _injetado = dict(_disco)
    _dir = "Fontes/05_Bibliografia-teorica"
    _injetado[_dir] = _disco[_dir] + ["PECA-NAO-DECLARADA_camada-A_2099.pdf"]
    _falhas = conferir_corpus_declarado(achados_por_diretorio=_injetado)
    assert len(_falhas) == 1, "a prova negativa 1 tinha de reprovar uma vez"
    assert "PECA-NAO-DECLARADA" in _falhas[0], \
        "a falha tem de NOMEAR o arquivo nao declarado, senao nao diz o que fazer"
    assert "PECA DA CAMADA A" in _falhas[0], \
        "a falha tem de fazer a pergunta, que e o que passou em 27/11"

    # PROVA NEGATIVA 2 -- arquivo declarado desaparece do disco. A guarda vigia
    # a contagem, e contagem muda nos dois sentidos.
    _injetado2 = dict(_disco)
    _injetado2[_dir] = _disco[_dir][:-1]
    assert conferir_corpus_declarado(achados_por_diretorio=_injetado2), \
        "a prova negativa 2 tinha de reprovar: arquivo a menos tambem e mudanca"

    # PROVA NEGATIVA 3 -- TROCA de arquivo com a contagem intacta. E o caso que
    # a primeira versao desta guarda, de contagem, NAO via: ela reprova aqui
    # porque a linha de base carrega identidade.
    _injetado3 = dict(_disco)
    _injetado3[_dir] = _disco[_dir][:-1] + ["OUTRO-ARQUIVO-QUALQUER.pdf"]
    _falhas3 = conferir_corpus_declarado(achados_por_diretorio=_injetado3)
    assert len(_falhas3) == 1, \
        "troca de arquivo com contagem intacta tinha de reprovar"
    assert "APARECEU" in _falhas3[0] and "SAIU" in _falhas3[0], \
        "a falha de troca tem de dizer o que entrou E o que saiu"
    assert len(_disco[_dir]) == len(_injetado3[_dir]), \
        "a prova 3 so vale se a contagem nao mudar"

    # PROVA NEGATIVA 4 -- a contagem derivada da linha de base bate com o disco
    # hoje. Nao ha segundo numero digitado para envelhecer, e esta linha prova
    # que a lista nao ficou atras do disco sem que a guarda visse.
    for _d, _esperados in BASE_ARQUIVOS_POR_DIRETORIO.items():
        assert len(set(_esperados)) == len(_esperados), \
            "nome repetido na linha de base de " + _d
        assert set(_esperados) == set(arquivos_do_diretorio(_d)), \
            "a linha de base de {} nao e o disco de hoje".format(_d)

    # ---------------------------------------------------------------------
    # A GUARDA IRMA, de LIDOS, e as quatro provas negativas dela
    # ---------------------------------------------------------------------
    # A ROTA PASSOU A SER DERIVADA DO CAMINHO (27/11/2026). Peca com arquivo no
    # corpus e CORPUS porque o arquivo esta la, e nao porque alguem a escreveu
    # em dois dicionarios. Estas tres linhas provam o conserto: as CINCO pecas
    # que LIDOS declarava com arquivo e NO_CORPUS nao conhecia eram
    # classificadas como ABERTO (3) e VITRINE (2), e a cifra `legiveis hoje`
    # saia subdeclarada em dois.
    _so_em_lidos = [d for d in LIDOS
                    if d not in NO_CORPUS and _caminho_de_lidos(d)]
    assert _so_em_lidos, \
        "a prova do conserto da rota precisa de peca declarada so em LIDOS"
    _linhas_por_doi = {r["doi"]: r for r in linhas}
    for _doi in _so_em_lidos:
        assert arquivo_declarado(_doi), \
            "arquivo declarado em LIDOS tinha de ser achado: " + _doi
        assert rota(_linhas_por_doi[_doi], {"achado": False}) == "CORPUS", \
            "peca com arquivo no corpus tem de rotear CORPUS: " + _doi

    # Hoje a guarda irma tem de estar limpa, e a lista de excecoes VAZIA por
    # medicao -- as 16 pecas lidas declaram caminho e os 16 arquivos existem.
    assert not conferir_lidos_declarados(), \
        "a guarda irma reprova hoje: " + " | ".join(conferir_lidos_declarados())
    assert not LIDOS_SEM_ARQUIVO, \
        "em 27/11/2026 nenhuma peca lida estava sem arquivo; se isso mudou, " \
        "esta linha e o lugar de registrar a mudanca"

    # PROVA NEGATIVA 5 -- peca lida que nao nomeia arquivo e nao esta declarada
    # como lida on-line. E o SILENCIO que a guarda existe para reprovar.
    _doi_falso = "10.0000/prova-negativa-lidos"
    LIDOS[_doi_falso] = ("27/11 prova", "sem arquivo", None)
    try:
        _f = conferir_lidos_declarados()
        assert any(_doi_falso in x for x in _f), \
            "peca lida sem arquivo e sem declaracao tinha de reprovar"
        assert any("ON-LINE" in x for x in _f), \
            "a falha tem de dizer o que fazer: declarar leitura on-line"
        # PROVA NEGATIVA 6 -- declarada a excecao, a guarda passa. E o caso
        # legitimo de Castaneda, que nao pode ser reprovado.
        LIDOS_SEM_ARQUIVO[_doi_falso] = "prova negativa: leitura on-line"
        try:
            assert not conferir_lidos_declarados(), \
                "excecao declarada tinha de liberar a peca"
        finally:
            del LIDOS_SEM_ARQUIVO[_doi_falso]
    finally:
        del LIDOS[_doi_falso]

    # PROVA NEGATIVA 7 -- excecao OCIOSA: declarada para peca que tem arquivo.
    # A licao de 27/10/2026: excecao que ninguem confere e excecao que mente.
    _doi_com_arquivo = next(d for d in LIDOS if _caminho_de_lidos(d))
    LIDOS_SEM_ARQUIVO[_doi_com_arquivo] = "prova negativa de excecao ociosa"
    try:
        assert any("ociosa" in x for x in conferir_lidos_declarados()), \
            "excecao para peca que tem arquivo tinha de reprovar"
    finally:
        del LIDOS_SEM_ARQUIVO[_doi_com_arquivo]

    # PROVA NEGATIVA 9 -- O CONTRATO DO CACHE: a ULTIMA linha vence. E disso que
    # a reconciliacao de 27/11/2026 depende -- ela ACRESCENTA 24 linhas sobre as
    # 43 de 13/10 sem sobrescrever nenhuma, porque o arquivo e o registro datado
    # da consulta. Se este comportamento virasse "a primeira vence", o cache
    # passaria a devolver o estado de outubro em silencio.
    _duas = [
        '{"doi_consultado": "10.0000/prova", "achado": true, "oa_status": "closed"}',
        '{"doi_consultado": "10.0000/prova", "achado": true, "oa_status": "green",'
        ' "medido_em": "27/11/2026"}',
    ]
    _lido = cache_lido(linhas=_duas)
    assert len(_lido) == 1, "duas linhas do mesmo DOI dao um registro"
    assert _lido["10.0000/prova"]["oa_status"] == "green", \
        "a ULTIMA linha do cache tem de vencer: a reconciliacao depende disso"
    assert _lido["10.0000/prova"].get("medido_em") == "27/11/2026"
    # E a ordem inversa prova que o contrato e de posicao, nao de conteudo.
    assert cache_lido(linhas=list(reversed(_duas)))[
        "10.0000/prova"]["oa_status"] == "closed"

    # PROVA NEGATIVA 10 -- o cache de verdade tem linha repetida, de proposito,
    # e o registro antigo nao foi perdido: ha mais linhas que DOIs distintos.
    if CACHE.exists():
        _n_linhas = sum(1 for _l in io.open(CACHE, encoding="utf-8")
                        if _l.strip())
        assert _n_linhas >= len(cache_lido()), \
            "o cache nao pode ter menos linhas que DOIs"

    # PROVA NEGATIVA 8 -- caminhos DIFERENTES para o mesmo DOI nos dois
    # dicionarios. E a forma que a divergencia toma quando alguem move um
    # arquivo e atualiza so um dos dois lugares.
    _doi_nos_dois = next(d for d in LIDOS if d in NO_CORPUS)
    _guardado = NO_CORPUS[_doi_nos_dois]
    NO_CORPUS[_doi_nos_dois] = "Fontes/05_Bibliografia-teorica/OUTRO-CAMINHO.pdf"
    try:
        assert any("DIFERENTES" in x for x in conferir_lidos_declarados()), \
            "caminhos divergentes para o mesmo DOI tinham de reprovar"
    finally:
        NO_CORPUS[_doi_nos_dois] = _guardado

    print("autoteste OK — itens da triagem, normalizador, as quatro rotas, os quatro "
          "estados, as duas guardas de declaracao (disco e LIDOS), o contrato do "
          "cache e dez provas negativas")


def sem_cache(linhas, guardado):
    """Os DOIs da camada A sem registro no cache, sem repetição, na ordem da triagem.

    É o critério que `main()` usa para consultar a rede. A guarda `conferir_planilha_camada_a.py`
    usa o mesmo para reprovar sem consultar: um só lugar. Compara sem caixa, como `main()`
    sempre comparou."""
    conhecidos = {k.lower() for k in guardado}
    return list(dict.fromkeys(r["doi"] for r in linhas if r["doi"].lower() not in conhecidos))


def montar_planilha(linhas, guardado):
    """A planilha em memória, já ordenada, e os títulos que divergem do OpenAlex.

    É o cálculo que `main()` grava e que a guarda refaz. Não consulta a rede e não escreve
    nada: lê o ledger, o cache e o disco, e só isso."""
    saida, divergencias = [], []
    for r in linhas:
        reg = guardado.get(r["doi"], {"achado": False})
        if reg.get("achado") and normalizar(reg["titulo"]) != normalizar(r["titulo"]):
            divergencias.append((r["doi"], r["titulo"], reg["titulo"]))
        # ONDE de um item com arquivo no corpus e o caminho declarado em LIDOS. Sem isto a
        # coluna saia vazia para todo CORPUS que nao estava em NO_CORPUS (achado em 07/12/2026).
        declarado = LIDOS.get(r["doi"], ())
        caminho_lido = declarado[2] if len(declarado) > 2 else None
        saida.append({
            "rota": rota(r, reg),
            "estado": estado(r["doi"]),
            "nota": LIDOS.get(r["doi"], ("", ""))[1] or FICHAS.get(r["doi"], "")
                    or IMPEDIDOS.get(r["doi"], ""),
            "doi": r["doi"],
            "ano": r["ano"],
            "titulo": r["titulo"],
            "veiculo": r["veiculo"],
            "uso": r["uso"],
            "onde": NO_CORPUS.get(r["doi"]) or caminho_lido or reg.get("pdf_url") or reg.get("landing") or "",
            "licenca": reg.get("licenca", ""),
            "versao": reg.get("versao", ""),
            "oa_status": reg.get("oa_status", ""),
            "tipo_openalex": reg.get("tipo", ""),
        })
    saida.sort(key=lambda d: (["CORPUS", "ABERTO", "VITRINE", "FECHADO"].index(d["rota"]),
                              d["veiculo"], d["ano"]))
    return saida, divergencias


def serializar(saida):
    """Os bytes da planilha: UTF-8 com BOM e fim de linha CRLF, como o `csv` os escreve.

    `main()` grava estes bytes, e a guarda os compara com o arquivo. Um só formato, para que
    a comparação não possa divergir da escrita."""
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(saida[0].keys()))
    w.writeheader()
    w.writerows(saida)
    return buf.getvalue().encode("utf-8-sig")


def main():
    if "--autoteste" in sys.argv:
        autoteste()
        return 0

    linhas = carregar()
    if not linhas:
        print("ABORTA: a camada A esta vazia na triagem")
        return 1

    guardado = cache_lido()
    novos = []
    for doi in sem_cache(linhas, guardado):
        reg = consultar(doi)
        guardado[doi] = reg
        novos.append(reg)
        time.sleep(0.15)
    if novos:
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        with io.open(CACHE, "a", encoding="utf-8", newline="\n") as f:
            for reg in novos:
                f.write(json.dumps(reg, ensure_ascii=False) + "\n")
        print("consultei {} DOIs no OpenAlex; {} vieram do cache".format(
            len(novos), len(linhas) - len(novos)))
    else:
        print("todos os {} vieram do cache de {}".format(len(linhas), CACHE.relative_to(RAIZ)))

    saida, divergencias = montar_planilha(linhas, guardado)
    contagem = {"CORPUS": 0, "ABERTO": 0, "VITRINE": 0, "FECHADO": 0}
    leitura = {"LIDO": 0, "FICHA": 0, "IMPEDIDO": 0, "PENDENTE": 0}
    for d in saida:
        contagem[d["rota"]] += 1
        leitura[d["estado"]] += 1
    SAIDA.write_bytes(serializar(saida))

    print()
    print("| Estado da leitura | Itens | O que significa |")
    print("|:--|--:|:--|")
    print("| LIDO na fonte | {} | obra aberta e lida — o passo 3 |".format(leitura["LIDO"]))
    print("| FICHA, sem leitura | {} | primeira leva, 01/09: metadado conferido |".format(leitura["FICHA"]))
    print("| IMPEDIDO | {} | sem camada de texto, sem arquivo, ou fora do volume |".format(leitura["IMPEDIDO"]))
    print("| PENDENTE | {} | **é o que falta da tarefa 17** |".format(leitura["PENDENTE"]))
    print("| **Total** | **{}** | |".format(sum(leitura.values())))

    # LIDO nao implica arquivo no corpus, e essa confusao enganou o projeto por
    # oito dias: ver o comentario de LIDOS. A conta abaixo e a correcao.
    sem_arquivo, inexistentes = [], []
    for doi, dados in LIDOS.items():
        caminho = dados[2] if len(dados) > 2 else None
        if not caminho:
            sem_arquivo.append(doi)
        elif not (RAIZ / caminho).exists():
            inexistentes.append((doi, caminho))
    print()
    print("**Dos {} lidos, {} tem arquivo no corpus e {} foram lidos so on-line.** "
          "Leitura on-line nao ancora pagina: `conferir_paginas.py` abre o PDF do "
          "corpus.".format(len(LIDOS), len(LIDOS) - len(sem_arquivo), len(sem_arquivo)))
    for doi in sem_arquivo:
        print("  - sem arquivo: {} — {}".format(doi, LIDOS[doi][1][:60]))
    for doi, caminho in inexistentes:
        print("  ! DECLARADO E AUSENTE: {} -> {}".format(doi, caminho))
    if inexistentes:
        raise SystemExit("caminho declarado em LIDOS nao existe em disco")
    print()
    print("| Rota | Itens | O que autoriza |")
    print("|:--|--:|:--|")
    print("| CORPUS | {} | ficha hoje, arquivo em `Fontes/` |".format(contagem["CORPUS"]))
    print("| ABERTO | {} | ficha hoje, texto integral livre |".format(contagem["ABERTO"]))
    print("| VITRINE | {} | só resumo e metadado do editor |".format(contagem["VITRINE"]))
    print("| FECHADO | {} | depende de acesso institucional |".format(contagem["FECHADO"]))
    print("| **Total** | **{}** | |".format(sum(contagem.values())))

    print()
    # Legivel e o que tem camada de texto: CORPUS e ABERTO menos o IMPEDIDO, que e arquivo
    # sem texto (o Tarrow de 2009). Somar a rota contava esse arquivo como legivel.
    legiveis = sum(1 for d in saida if d["rota"] in ("CORPUS", "ABERTO") and d["estado"] != "IMPEDIDO")
    print("Legíveis hoje: **{}** dos {}.".format(legiveis, len(carregar())))
    print("Planilha: {}".format(SAIDA.relative_to(RAIZ)))

    if divergencias:
        print()
        print("Divergência de título no terceiro registro — conferir na leitura:")
        for doi, a, b in divergencias:
            print("  {}\n    triagem : {}\n    OpenAlex: {}".format(doi, a, b))

    print()
    for rt in ("CORPUS", "ABERTO", "VITRINE"):
        itens = [d for d in saida if d["rota"] == rt]
        if not itens:
            continue
        print("### {} ({})".format(rt, len(itens)))
        for d in itens:
            print("- {} ({}) — {} | {} | {}".format(
                d["titulo"][:70], d["ano"], d["veiculo"][:34],
                d["licenca"] or d["oa_status"] or "—", d["onde"][:88]))
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
