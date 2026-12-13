#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Gerador do codebook do process tracing do 8 de Janeiro.

O JSON é a ÚNICA fonte da verdade. Este script lê
`process_tracing_8jan_eventos.json` e emite os outros dois formatos:

  - data/processed/process_tracing_8jan_eventos.csv     (UTF-8 com BOM, para Excel pt-BR)
  - data/processed/process_tracing_8jan_codebook.xlsx   (quatro abas)

Nunca edite o CSV ou o XLSX à mão: a próxima execução sobrescreve. Edite o JSON
e rode este script. Foi assim que a divergência entre formatos foi eliminada em
16/08/2026 — antes disso, CSV e JSON tinham esquemas diferentes.

Uso:  python scripts/gerar_codebook.py
"""

import csv
import json
import os
from collections import OrderedDict, defaultdict
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

RAIZ = Path(__file__).resolve().parent.parent
JSON_IN = RAIZ / "process_tracing_8jan_eventos.json"
CSV_OUT = RAIZ / "data/processed/process_tracing_8jan_eventos.csv"
XLSX_OUT = RAIZ / "data/processed/process_tracing_8jan_codebook.xlsx"

CABECALHOS = OrderedDict([
    ("id", "ID"), ("data_hora", "Data_Hora"), ("fase", "Fase"),
    ("ator_grupo", "Ator_Grupo"), ("repertorio_acao", "Repertorio_Acao"),
    ("target_alvo", "Target_Alvo"), ("framing_narrativa", "Framing_Narrativa"),
    ("resposta_estatal", "Resposta_Estatal"), ("mecanismo_causal", "Mecanismo_Causal"),
    ("autonomia_movimento", "Autonomia_Movimento"),
    ("grade_funcional", "Grade_Funcional"),
    ("fonte_trecho", "Fonte_Trecho"), ("fonte_url", "Fonte_URL"),
    ("fonte_local", "Fonte_Local"), ("fonte_pagina", "Fonte_Pagina"),
    ("status_verificacao", "Status_Verificacao"), ("status_classe", "Status_Classe"),
    ("nota_auditoria", "Nota_Auditoria"),
])

# Definições do dicionário de variáveis. Sai na aba `Dicionario` do XLSX e é o
# que um parecerista lê para entender o que cada campo significa.
DICIONARIO = [
    ("id", "Identificador do sub-evento. Sufixo alfabético (PT-03A) indica registro inserido em revisão posterior, mantendo a ordem cronológica.", "texto", "PT-01 … PT-62 com sufixos", "atribuído pelo pesquisador"),
    ("data_hora", "Data e, quando aplicável, hora do sub-evento. Granularidade variável: de 'jun/2013' a '08/01/2023 15h16'.", "texto", "livre", "fonte"),
    ("fase", "Fase do process tracing.", "categórico", "T-1 Conjuntural · T-1 Operacional · T0 Mobilização · T0 Execução · T0 Resposta tática/política · T+1 (várias)", "atribuído pelo pesquisador"),
    ("ator_grupo", "Quem age. Indivíduo, órgão, corporação ou coletivo.", "texto", "livre", "fonte"),
    ("repertorio_acao", "O que foi feito, no vocabulário de repertórios de Tilly.", "texto", "livre", "fonte + leitura do pesquisador"),
    ("target_alvo", "Contra quem ou o quê a ação se dirige.", "texto", "livre", "fonte + leitura do pesquisador"),
    ("framing_narrativa", "Enquadramento invocado pelos atores, preferencialmente em suas próprias palavras.", "texto", "livre", "fonte"),
    ("resposta_estatal", "Reação do Estado ao sub-evento, inclusive a omissão.", "texto", "livre", "fonte"),
    ("mecanismo_causal", "ATRIBUIÇÃO ANALÍTICA do pesquisador, derivada de Dynamics of Contention. NÃO é citação da fonte e não deve ser lido como achado estabelecido.", "texto", "livre", "pesquisador"),
    ("autonomia_movimento", "ATRIBUIÇÃO ANALÍTICA do pesquisador, e a única que exige âncora: grau de autonomia do movimento em relação à liderança — a pergunta central da pesquisa. Entrou em 16/10/2026, decisão 3 da tarefa 26(c). VAZIO = NÃO CODIFICADO, e não 'não se aplica' nem 'lido, não documentado': é registro que ninguém leu ainda sob esta pergunta. A contagem do vazio sai no passo 4 do ciclo.", "categórico", "Autonomia relativa · Autonomia com encorajamento de cima · Conduzido por patrocínio de setor organizado · Não se aplica · Lido, não documentado · (vazio) = não codificado", "fonte lida, com página — valor diferente de 'Não se aplica' sem fonte_pagina derruba o ciclo"),
    ("grade_funcional", "FUNÇÃO DO ENQUADRAMENTO, atribuída pelo analista com a grade de Snow, Vliegenthart e Ketelaars (2019): D diagnóstico, P prognóstico, M motivacional e C contraquadro são as tarefas do quadro; N = não é quadro de ação coletiva; combinações na ordem D·P·M·C quando um campo acumula funções. — = campo vazio (o registro não declara enquadramento); ∅ = ausência MEDIDA na literatura lida (PT-01). Entrou em 10/12/2026, decisão 'faça isso e elabore esse campo'. A base de cada valor é o próprio framing_narrativa, e o critério está em docs/referencial/02_GRADE-FUNCIONAL-ENQUADRAMENTO.md.", "categórico", "D · P · M · C e combinações (DP, DPM…) · N · — (vazio declarado) · ∅ (ausência medida)", "inferência declarada do analista, sem folha por valor — base: framing_narrativa"),
    ("fonte_trecho", "Referência e, quando há, transcrição literal do trecho que sustenta o registro.", "texto", "livre", "fonte"),
    ("fonte_url", "URL da fonte, quando pública.", "url", "livre", "fonte"),
    ("fonte_local", "Caminho do arquivo em Fontes/, relativo à raiz do projeto. Vários documentos separados por '; '.", "caminho", "ver aba Inventario_Fontes", "auditoria de 16/08/2026"),
    ("fonte_pagina", "Página citada, prefixada pelo código curto do documento — 'CPMI: 646, 711 | Cappelli: 55, 57'. Os números são índices de página do arquivo PDF (a 'folha' das conferências), usados para abrir o documento; não são localizadores de citação. Na prosa, a página citada é a do próprio documento, com 'p.' (ABNT NBR 10520:2023). O prefixo existe para que a página nunca fique atribuída ao documento errado.", "texto estruturado", "COD: n[, n] [| COD: n]", "extraído de fonte_trecho, conferido manualmente"),
    ("status_verificacao", "Status em texto livre, com a nuance de cada caso. Preservado integralmente.", "texto", "livre", "pesquisador"),
    ("status_classe", "Redução do status a vocabulário controlado, para contagem e filtro.", "categórico", "Confirmado em fonte primária · Confirmado · A verificar · Inferência do analista ('Contextual' saiu em 08/10/2026: era isenção da cobrança de âncora)", "derivado de status_verificacao"),
    ("nota_auditoria", "O que a auditoria de fontes alterou neste registro e por quê. Vazio = registro não tocado.", "texto", "livre", "auditoria de 16/08/2026"),
]

# Procedência de cada arquivo do corpus. 'espelho' significa que o documento traz
# identificação oficial mas não foi localizado em domínio oficial — distinção que
# precisa ficar declarada em pesquisa científica.
PROCEDENCIA = {
    "Fontes/09_Arquivamento-web/AgenciaBrasil_2024-02-01_MPF-arquiva-Ibaneis-e-Torres_PT-63.html":
        ("Agência Brasil (EBC), https://agenciabrasil.ebc.com.br/politica/noticia/2024-02/8-de-janeiro-mpf-arquiva-investigacoes-contra-ibaneis-e-torres; cópia byte-idêntica ao arquivo capturado em 08/12/2026 23:06", "arquivamento web",
         "Página de PT-63, arquivada em 09/12/2026. Fora do git até a decisão do pesquisador sobre versionar as páginas novas."),
    "Fontes/09_Arquivamento-web/AgenciaBrasil_2024-08-16_PF-indicia-Torres-e-Vasques_PT-64.html":
        ("Agência Brasil (EBC), https://agenciabrasil.ebc.com.br/politica/noticia/2024-08/pf-indicia-torres-e-vasques-por-uso-ilegal-da-prf-nas-eleicoes-de-2022; cópia byte-idêntica ao arquivo capturado em 09/12/2026 14:28", "arquivamento web",
         "Página de PT-64, arquivada em 09/12/2026. Fora do git até a decisão do pesquisador sobre versionar as páginas novas."),
    "Fontes/09_Arquivamento-web/PF-nota_2024-11-21_Lista-de-indiciados_PT-65.html":
        ("Polícia Federal (gov.br/pf), https://www.gov.br/pf/pt-br/assuntos/noticias/2024/11/nota-a-imprensa-2013-pf-divulga-lista-de-indiciados-na-investigacao-que-apurou-golpe-de-estado-e-abolicao-violenta-do-estado-democratico-de-direito; cópia byte-idêntica ao arquivo capturado em 08/12/2026 23:06", "arquivamento web",
         "Página de PT-65, arquivada em 09/12/2026. Fora do git até a decisão do pesquisador sobre versionar as páginas novas."),
    "Fontes/09_Arquivamento-web/MPF-noticia_2025-04-22_Recebimento-Nucleo-2_PT-66.html":
        ("MPF (mpf.mp.br), https://www.mpf.mp.br/o-mpf/unidades/procuradoria-geral-da-republica-pgr/noticias/supremo-recebe-denuncia-da-pgr-e-transforma-em-reus-os-integrantes-do-nucleo-2-da-trama-golpista; cópia byte-idêntica ao arquivo capturado em 08/12/2026 23:05", "arquivamento web",
         "Página de PT-66, arquivada em 09/12/2026. Fora do git até a decisão do pesquisador sobre versionar as páginas novas."),
    "Fontes/09_Arquivamento-web/STF-noticias_2025-03-26_Recebimento-Nucleo-1_PT-67.html":
        ("STF (noticias.stf.jus.br), https://noticias.stf.jus.br/postsnoticias/stf-recebe-denuncia-contra-nucleo-1-por-tentativa-de-golpe-de-estado/; cópia byte-idêntica ao arquivo capturado em 09/12/2026 14:42", "arquivamento web",
         "Página de PT-67, arquivada em 09/12/2026. Fora do git até a decisão do pesquisador sobre versionar as páginas novas."),
    "Fontes/09_Arquivamento-web/STF-noticias_2025-04-22_Recebimento-Nucleo-2_PT-68.html":
        ("STF (noticias.stf.jus.br), https://noticias.stf.jus.br/postsnoticias/stf-recebe-denuncia-contra-acusados-mais-seis-acusados-de-tentativa-de-golpe/; cópia byte-idêntica ao arquivo capturado em 09/12/2026 14:42", "arquivamento web",
         "Página de PT-68, arquivada em 09/12/2026. Fora do git até a decisão do pesquisador sobre versionar as páginas novas."),
    "Fontes/09_Arquivamento-web/STF-noticias_2025-05-06_Recebimento-Nucleo-4_PT-69.html":
        ("STF (noticias.stf.jus.br), https://noticias.stf.jus.br/postsnoticias/stf-aceita-denuncia-contra-integrantes-do-nucleo-4-por-tentativa-de-golpe/; cópia byte-idêntica ao arquivo capturado em 09/12/2026 14:35", "arquivamento web",
         "Página de PT-69, arquivada em 09/12/2026. Fora do git até a decisão do pesquisador sobre versionar as páginas novas."),
    "Fontes/09_Arquivamento-web/STF-noticias_2025-05-20_Recebimento-Nucleo-3_PT-70.html":
        ("STF (noticias.stf.jus.br), https://noticias.stf.jus.br/postsnoticias/stf-aceita-denuncia-contra-dez-integrantes-do-nucleo-3-por-tentativa-de-golpe/; cópia byte-idêntica ao arquivo capturado em 09/12/2026 14:35", "arquivamento web",
         "Página de PT-70, arquivada em 09/12/2026. Fora do git até a decisão do pesquisador sobre versionar as páginas novas."),
    "Fontes/09_Arquivamento-web/STF-noticias_2025-10-21_Condenacao-Nucleo-4_PT-71.html":
        ("STF (noticias.stf.jus.br), https://noticias.stf.jus.br/postsnoticias/stf-condena-os-sete-reus-do-nucleo-4-da-tentativa-de-golpe-de-estado/; cópia byte-idêntica ao arquivo capturado em 09/12/2026 14:35", "arquivamento web",
         "Página de PT-71, arquivada em 09/12/2026. Fora do git até a decisão do pesquisador sobre versionar as páginas novas."),
    "Fontes/09_Arquivamento-web/STF-noticias_2025-10-21_Penas-AP-2694_PT-71.html":
        ("STF (noticias.stf.jus.br), https://noticias.stf.jus.br/postsnoticias/ap-2694-penas-do-nucleo-4-variam-de-sete-a-17-anos-de-prisao/; cópia byte-idêntica ao arquivo capturado em 09/12/2026 14:37", "arquivamento web",
         "Página de PT-71, arquivada em 09/12/2026. Fora do git até a decisão do pesquisador sobre versionar as páginas novas."),
    "Fontes/09_Arquivamento-web/STF-noticias_2025-11-18_Condenacao-Nucleo-3_PT-72.html":
        ("STF (noticias.stf.jus.br), https://noticias.stf.jus.br/postsnoticias/stf-condena-nove-reus-do-nucleo-3-da-tentativa-de-golpe-de-estado/; cópia byte-idêntica ao arquivo capturado em 09/12/2026 14:35", "arquivamento web",
         "Página de PT-72, arquivada em 09/12/2026. Fora do git até a decisão do pesquisador sobre versionar as páginas novas."),
    "Fontes/09_Arquivamento-web/STF-noticias_2025-11-18_Penas-AP-2696_PT-72.html":
        ("STF (noticias.stf.jus.br), https://noticias.stf.jus.br/postsnoticias/ap-2696-penas-do-nucleo-3-variam-de-um-ano-e-11-meses-a-24-anos-de-prisao/; cópia byte-idêntica ao arquivo capturado em 09/12/2026 14:37", "arquivamento web",
         "Página de PT-72, arquivada em 09/12/2026. Fora do git até a decisão do pesquisador sobre versionar as páginas novas."),
    "Fontes/09_Arquivamento-web/STF-noticias_2025-12-16_Condenacao-Nucleo-2_PT-73.html":
        ("STF (noticias.stf.jus.br), https://noticias.stf.jus.br/postsnoticias/primeira-turma-do-stf-condena-cinco-reus-do-nucleo-2-por-tentativa-de-golpe/; cópia byte-idêntica ao arquivo capturado em 09/12/2026 14:35", "arquivamento web",
         "Página de PT-73, arquivada em 09/12/2026. Fora do git até a decisão do pesquisador sobre versionar as páginas novas."),
    "Fontes/09_Arquivamento-web/STF-noticias_2025-12-16_Penas-AP-2693_PT-73.html":
        ("STF (noticias.stf.jus.br), https://noticias.stf.jus.br/postsnoticias/ap-2693-penas-do-nucleo-2-variam-de-oito-anos-e-seis-meses-a-26-anos-e-seis-meses-de-prisao/; cópia byte-idêntica ao arquivo capturado em 09/12/2026 14:37", "arquivamento web",
         "Página de PT-73, arquivada em 09/12/2026. Fora do git até a decisão do pesquisador sobre versionar as páginas novas."),
    "Fontes/09_Arquivamento-web/STF-noticias_2025-12-17_Julgamentos-concluidos_PT-74.html":
        ("STF (noticias.stf.jus.br), https://noticias.stf.jus.br/postsnoticias/stf-concluiu-julgamento-de-acoes-contra-reus-que-planejaram-golpe-de-estado/; cópia byte-idêntica ao arquivo capturado em 09/12/2026 14:35", "arquivamento web",
         "Página de PT-74, arquivada em 09/12/2026. Fora do git até a decisão do pesquisador sobre versionar as páginas novas."),
    "Fontes/09_Arquivamento-web/STF-noticias_2025-10-23_Carta-rogatoria-Paulo-Figueiredo_PT-74.html":
        ("STF (noticias.stf.jus.br), https://noticias.stf.jus.br/postsnoticias/relator-determina-notificacao-de-paulo-figueiredo-por-carta-rogatoria/; cópia byte-idêntica ao arquivo capturado em 09/12/2026 14:56", "arquivamento web",
         "Página de PT-74, arquivada em 09/12/2026. Fora do git até a decisão do pesquisador sobre versionar as páginas novas."),
    "Fontes/09_Arquivamento-web/STF-noticias_2025-12-26_Preventiva-Silvinei_PT-75.html":
        ("STF (noticias.stf.jus.br), https://noticias.stf.jus.br/postsnoticias/stf-determina-prisao-preventiva-de-silvinei-vasques-apos-fuga-do-brasil/; cópia byte-idêntica ao arquivo capturado em 09/12/2026 14:35", "arquivamento web",
         "Página de PT-75, arquivada em 09/12/2026. Fora do git até a decisão do pesquisador sobre versionar as páginas novas."),
    "Fontes/09_Arquivamento-web/STF-noticias_2026-04-24_Cumprimento-Nucleo-2_PT-76.html":
        ("STF (noticias.stf.jus.br), https://noticias.stf.jus.br/postsnoticias/stf-determina-inicio-do-cumprimento-de-pena-de-condenados-do-nucleo-2-por-tentativa-de-golpe/; cópia byte-idêntica ao arquivo capturado em 09/12/2026 14:35", "arquivamento web",
         "Página de PT-76, arquivada em 09/12/2026. Fora do git até a decisão do pesquisador sobre versionar as páginas novas."),
    "Fontes/09_Arquivamento-web/STF-noticias_2026-02-02_ANPP-Nucleo-3_PT-77.html":
        ("STF (noticias.stf.jus.br), https://noticias.stf.jus.br/postsnoticias/stf-homologa-acordo-entre-pgr-e-dois-militares-do-nucleo-3-da-tentativa-de-golpe/; cópia byte-idêntica ao arquivo capturado em 09/12/2026 14:46", "arquivamento web",
         "Página de PT-77, arquivada em 09/12/2026. Fora do git até a decisão do pesquisador sobre versionar as páginas novas."),
    "Fontes/09_Arquivamento-web/STF-noticias_2025-12-18_Recebimento-bomba-aeroporto_PT-78.html":
        ("STF (noticias.stf.jus.br), https://noticias.stf.jus.br/postsnoticias/stf-tem-unanimidade-para-abrir-acao-penal-contra-acusados-de-tentar-explodir-bomba-no-aeroporto-de-brasilia/; cópia byte-idêntica ao arquivo capturado em 09/12/2026 14:42", "arquivamento web",
         "Página de PT-78, arquivada em 09/12/2026. Fora do git até a decisão do pesquisador sobre versionar as páginas novas."),
    "Fontes/09_Arquivamento-web/Correio-Braziliense_2023-10-04_Bomba-condenacao_PT-79.md":
        ("Correio Braziliense, https://www.correiobraziliense.com.br/cidades-df/2023/10/5131037-justica-aumenta-condenacao-de-reu-que-tentou-explodir-bomba-em-brasilia.html; transcrição literal de cópia capturada em 09/12/2026 14:46", "arquivamento web",
         "Transcrição literal de PT-79, com trechos entre aspas simples; a cópia HTML não é versionada (item 77 da pasta 08)."),
    "Fontes/09_Arquivamento-web/SBT-News_2026-08-21_Cassacao-aposentadoria_PT-80.md":
        ("SBT News, https://sbtnews.sbt.com.br/noticia/politica/stf-determina-cassacao-da-aposentadoria-de-silvinei-vasques; transcrição literal de cópia capturada em 09/12/2026 11:17", "arquivamento web",
         "Transcrição literal de PT-80, com trechos entre aspas simples; a cópia HTML não é versionada (item 77 da pasta 08)."),
    # SULLIVAN e EKMAN, ACRESCENTADOS EM 07/12/2026: o pesquisador baixou os dois
    # PDFs da SAGE e os enviou. A rota fica aqui para o manifesto não ficar
    # com "NAO DECLARADA".
    "Fontes/05_Bibliografia-teorica/SULLIVAN_Subnational-state-capacity-repression-protest.pdf":
        ("SAGE (journals.sagepub.com), arquivo enviado pelo pesquisador em 07/12/2026; "
         "OpenAlex registra publishedVersion, cc-by", "literatura",
         "SULLIVAN, Heather. 'Subnational State Capacity and the Repression of Protest: "
         "Evidence from Mexico'. Political Research Quarterly, 2020. DOI 10.1177/1065912920919494. "
         "LIDA INTEGRALMENTE EM 07/12/2026. NAO ANCORA REGISTRO: nenhum registro do codebook a cita. "
         "Entrou na camada A pela triagem das sinteses."),
    "Fontes/05_Bibliografia-teorica/EKMAN_Anti-refugee-mobilization-social-media.pdf":
        ("SAGE (journals.sagepub.com), arquivo enviado pelo pesquisador em 07/12/2026; "
         "licença CC BY-NC 4.0 impressa na primeira página", "literatura",
         "EKMAN, Mattias. 'Anti-refugee Mobilization in Social Media: The Case of Soldiers of Odin'. "
         "Social Media + Society, jan.-mar. 2018. DOI 10.1177/2056305118764431. "
         "LIDA INTEGRALMENTE EM 07/12/2026. NAO ANCORA REGISTRO: nenhum registro do codebook a cita. "
         "Entrou na camada A pela triagem das sinteses."),
    # ONZE DA PASTA Fontes/Artigos, DECLARADOS EM 07/12/2026: enviados pelo pesquisador, lidos
    # integralmente e declarados em LIDOS (camada A). NENHUM registro do codebook os cita nesta data.
    "Fontes/Artigos/12 alimi2018.pdf":
        ("Arquivo enviado pelo pesquisador (pasta Artigos), declarado em 07/12/2026", "literatura",
         "ALIMI, Eitan Y. e MANEY, Gregory M. 'Focusing on Focusing Events'. Sociological Forum, 2018. DOI 10.1111/socf.12442. "
         "LIDA INTEGRALMENTE EM 07/12/2026. NAO ANCORA REGISTRO: leitura declarada em LIDOS."),
    "Fontes/Artigos/12 mahoney2012.pdf":
        ("Arquivo enviado pelo pesquisador (pasta Artigos), declarado em 07/12/2026", "literatura",
         "MAHONEY, James. 'The Logic of Process Tracing Tests in the Social Sciences'. Sociological Methods & Research, 2012. DOI 10.1177/0049124112437709. "
         "LIDA INTEGRALMENTE EM 07/12/2026. NAO ANCORA REGISTRO: leitura declarada em LIDOS."),
    "Fontes/Artigos/5 falleti2009.pdf":
        ("Arquivo enviado pelo pesquisador (pasta Artigos), declarado em 07/12/2026", "literatura",
         "FALLETI, Tulia G. e LYNCH, Julia F. 'Context and Causal Mechanisms in Political Analysis'. Comparative Political Studies, 2009. DOI 10.1177/0010414009331724. "
         "LIDA INTEGRALMENTE EM 07/12/2026. NAO ANCORA REGISTRO: leitura declarada em LIDOS."),
    "Fontes/Artigos/7 weyland2009.pdf":
        ("Arquivo enviado pelo pesquisador (pasta Artigos), declarado em 07/12/2026", "literatura",
         "WEYLAND, Kurt. 'The Diffusion of Revolution: 1848 in Europe and Latin America'. International Organization, 2009. DOI 10.1017/S0020818309090146. "
         "LIDA INTEGRALMENTE EM 07/12/2026. NAO ANCORA REGISTRO: leitura declarada em LIDOS."),
    "Fontes/Artigos/8 earl2010.pdf":
        ("Arquivo enviado pelo pesquisador (pasta Artigos), declarado em 07/12/2026", "literatura",
         "EARL, Jennifer e SOULE, Sarah A. 'The Impacts of Repression: The Effect of Police Presence and Action on Protest'. Research in Social Movements, Conflicts and Change, 2010. DOI 10.1108/S0163-786X(2010)0000030006. "
         "LIDA INTEGRALMENTE EM 07/12/2026. NAO ANCORA REGISTRO: leitura declarada em LIDOS."),
    "Fontes/Artigos/9 zald1966.pdf":
        ("Arquivo enviado pelo pesquisador (pasta Artigos), declarado em 07/12/2026", "literatura",
         "ZALD, Mayer N. e ASH, Roberta. 'Social Movement Organizations: Growth, Decay and Change'. Social Forces, 1966. DOI 10.1093/sf/44.3.327. "
         "LIDA INTEGRALMENTE EM 07/12/2026. NAO ANCORA REGISTRO: leitura declarada em LIDOS."),
    "Fontes/Artigos/tilly2002.pdf":
        ("Arquivo enviado pelo pesquisador (pasta Artigos), declarado em 07/12/2026", "literatura",
         "TILLY, Charles. 'Event Catalogs as Theories'. Sociological Theory, 2002. DOI 10.1111/1467-9558.00161. "
         "LIDA INTEGRALMENTE EM 07/12/2026. NAO ANCORA REGISTRO: leitura declarada em LIDOS."),
    "Fontes/Artigos/3 Case-Study-Research.pdf":
        ("Arquivo enviado pelo pesquisador (pasta Artigos), declarado em 07/12/2026", "literatura",
         "GERRING, John. 'Case Study Research: Principles and Practices'. Cambridge University Press. DOI 10.1017/CBO9780511803123 (a síntese registra 2006; o arquivo é a edição de 2007). "
         "LIDA INTEGRALMENTE EM 07/12/2026. NAO ANCORA REGISTRO: leitura declarada em LIDOS."),
    "Fontes/Artigos/1 Linking Mobilization Frames and Political Opportunities Insights from Regional Populism in Italy.pdf":
        ("Arquivo enviado pelo pesquisador (pasta Artigos), declarado em 07/12/2026", "literatura",
         "DIANI, Mario. 'Linking Mobilization Frames and Political Opportunities: Insights from Regional Populism in Italy'. American Sociological Review, 1996. DOI 10.2307/2096308. "
         "LIDA INTEGRALMENTE EM 07/12/2026. NAO ANCORA REGISTRO: leitura declarada em LIDOS."),
    "Fontes/Artigos/2 Framing Processes and Social Movements An Overview and Assessment.pdf":
        ("Arquivo enviado pelo pesquisador (pasta Artigos), declarado em 07/12/2026", "literatura",
         "BENFORD, Robert D. e SNOW, David A. 'Framing Processes and Social Movements: An Overview and Assessment'. Annual Review of Sociology, 2000. DOI 10.1146/annurev.soc.26.1.611. "
         "LIDA INTEGRALMENTE EM 07/12/2026. NAO ANCORA REGISTRO: leitura declarada em LIDOS."),
    "Fontes/Artigos/E-extremism-A-conceptual-framework-for-studying-the-online-far-right.pdf":
        ("Arquivo enviado pelo pesquisador (pasta Artigos), declarado em 07/12/2026", "literatura",
         "ZHANG, Xinyi e DAVIS, Mark. 'E-extremism: A conceptual framework for studying the online far right'. New Media & Society, 2022. DOI 10.1177/14614448221098360. "
         "LIDA INTEGRALMENTE EM 07/12/2026. NAO ANCORA REGISTRO: leitura declarada em LIDOS."),
    # TRES DA TAREFA 17, DECLARADOS EM 07/12/2026 (estado em data/estado_de_leitura.json).
    "Fontes/Artigos/tilly2008.pdf":
        ("Arquivo enviado pelo pesquisador (pasta Artigos), declarado em 07/12/2026", "literatura",
         "TILLY, Charles. 'Contentious Performances'. Cambridge University Press, 2008. DOI 10.1017/CBO9780511804366. "
         "LIDA INTEGRALMENTE EM 07/12/2026. NAO ANCORA REGISTRO: leitura declarada em LIDOS."),
    "Fontes/Artigos/goertz2012.pdf":
        ("Arquivo enviado pelo pesquisador (pasta Artigos), declarado em 07/12/2026", "literatura",
         "GOERTZ, Gary e MAHONEY, James. 'A Tale of Two Cultures: Qualitative and Quantitative Research in the Social Sciences'. Princeton University Press, 2012. DOI 10.23943/princeton/9780691149707.001.0001. "
         "LIDA INTEGRALMENTE EM 07/12/2026. NAO ANCORA REGISTRO: leitura declarada em LIDOS. E o LIVRO de 2012, nao o artigo homonimo de 2006 (DOI 10.1093/pan/mpj017), que NAO foi lido."),
    "Fontes/Artigos/diani2003.pdf":
        ("Arquivo enviado pelo pesquisador (pasta Artigos), declarado em 07/12/2026", "literatura",
         "OLIVER, Pamela E. e MYERS, Daniel J. 'Networks, Diffusion, and Cycles of Collective Action'. In: DIANI, Mario e McADAM, Doug (eds.). Social Movements and Networks. Oxford University Press, 2003. DOI 10.1093/0199251789.003.0008. "
         "Lida em PARTE: so o capitulo 8 (folhas 194-224 do PDF) foi lido integralmente em 07/12/2026; o volume (369 p.) nao foi lido. NAO ANCORA REGISTRO: leitura declarada em LIDOS."),
    # OS DOIS DO IPHAN, ACRESCENTADOS EM 05/11/2026. Eles entraram no
    # manifesto em 28/10 (8b16372) SEM entrar aqui, de modo que a linha
    # do manifesto carregava uma rota que este gerador nao reproduz --
    # e a regeneracao de hoje devolveu "NAO DECLARADA" para as duas.
    # A rota ja estava escrita no item 97 da agenda e no LEIA-ME das
    # fontes; o que faltava era ela morar onde o gerador le.
    "Fontes/03_T0_8-de-janeiro/IPHAN-DF_Relatorio-Preliminar-Vistoria-Bens-Culturais_2023-01-12.pdf":
        ("Iphan/MinC — snapshot do Internet Archive da URL oficial em gov.br "
         "(o portal devolve 401 e a notícia exige autenticação desde então)",
         "oficial",
         "Relatório preliminar de vistoria dos bens culturais, 12/01/2023. É o DOC 366 "
         "que a CPMI cita. Ancora PT-38."),
    "Fontes/03_T0_8-de-janeiro/IPHAN-DF_Relatorio-Vistoria-Bens-Culturais_2023-03-02.pdf":
        ("Iphan/MinC — snapshot do Internet Archive da URL oficial em gov.br "
         "(o portal devolve 401 e a notícia exige autenticação desde então)",
         "oficial",
         "Relatório de vistoria dos bens culturais, 02/03/2023, com os laudos de "
         "conservação peça por peça. Ancora PT-38."),
    "Fontes/04_T+1_Resposta-institucional/CPMI-8-de-Janeiro_Relatorio-Final_2023-10-17.pdf":
        ("Senado Federal — senado.leg.br", "oficial", "Espinha dorsal de T0. Numeração impressa coincide com a do PDF."),
    "Fontes/04_T+1_Resposta-institucional/STF_AP-2668_Acordao_Condenacao_2025-09-11.pdf":
        ("STF — redir.stf.jus.br", "oficial", "Inteiro teor com todos os votos."),
    "Fontes/04_T+1_Resposta-institucional/STF_Pet-14129_Decisao-Prisao-Preventiva_2025-11-22.pdf":
        ("STF — PDF hospedado pela Agência Brasil (EBC)", "oficial",
         "Decisão do min. Alexandre de Moraes na Pet 14.129/DF, 22/11/2025, 17 p. Decreta a "
         "prisão preventiva. Ancora PT-58. ATENÇÃO: processo DISTINTO da AP 2668 — trata de "
         "coação no curso do processo, obstrução e art. 359-L."),
    "Fontes/04_T+1_Resposta-institucional/STF_EP-169_Decisao-Transferencia-Papuda_2026-01-15.pdf":
        ("STF — bucket noticias-stf-wp-prd (S3)", "oficial",
         "Decisão do min. Alexandre de Moraes na EP 169/DF, 15/01/2026, 36 p. Transferência para "
         "Sala de Estado Maior no 19º BPM, na Papuda. Ancora PT-59."),
    "Fontes/04_T+1_Resposta-institucional/STF_EP-169_Decisao-Prisao-Domiciliar_2026-03-24.pdf":
        ("STF — portal.stf.jus.br/processos/downloadPeca.asp", "oficial",
         "Decisão do min. Alexandre de Moraes na EP 169/DF, 24/03/2026, 40 p. Autoriza prisão "
         "domiciliar humanitária por 90 dias da alta médica. Ancora PT-60."),
    # AS TRES ABAIXO entraram em 25/10/2026 (item 89), por encaminhamento do
    # pesquisador, e sao de um tipo que o eixo 09 ainda nao tinha: pagina web
    # que ANCORA transcricao, com codigo em `registro_documentos` e citacao em
    # `fonte_pagina`. As cinco anteriores sao corroboracao, sem codigo. O cache
    # de folha (item 88) provou que as tres transcricoes nao estavam nos
    # acordaos citados por `inteiro teor` -- eram manchetes destas paginas.
    #
    # O PORTAL DO STF RESPONDEU 504 DE WAF na primeira tentativa, com corpo de
    # "requested URL was rejected" e id de suporte F5, e 200 na segunda, com
    # cabecalhos de navegador completos. Nao houve captcha nem desafio de
    # script: so User-Agent e Accept. Quem repetir a coleta deve esperar o
    # mesmo, e repetir a chamada.
    "Fontes/09_Arquivamento-web/STF-noticias_Suspeicao-Moro_PT-06B.html":
        ("STF — noticias.stf.jus.br, curl com cabeçalhos de navegador",
         "arquivamento web",
         "Nota institucional do portal do STF (23/03/2021) cuja MANCHETE é a "
         "transcrição de PT-06B. ÂNCORA, não corroboração: citada em "
         "`fonte_pagina` por localizador estrutural. Setor público. NÃO é a "
         "peça do ato — o acórdão do HC 164.493 é."),
    "Fontes/09_Arquivamento-web/AgenciaBrasil_2021-06_Moro-parcial-triplex_PT-06B.html":
        ("Agência Brasil (EBC) — curl", "arquivamento web",
         "Matéria de 23/06/2021 cuja MANCHETE é a segunda transcrição de "
         "PT-06B, a que o registro declara como corroboração do portal do "
         "STF. ÂNCORA. Setor público (EBC)."),
    "Fontes/09_Arquivamento-web/STF-noticias_Penas-16-a-27-anos_PT-56.html":
        ("STF — noticias.stf.jus.br, curl com cabeçalhos de navegador",
         "arquivamento web",
         "Nota institucional do portal do STF (11/09/2025) cuja MANCHETE é a "
         "transcrição de PT-56. ÂNCORA. Setor público. NÃO é a peça do ato — "
         "o acórdão da AP 2668 é."),
    "Fontes/09_Arquivamento-web/AgenciaBrasil_2017-07-12_Condenacao-Lula_PT-03A.html":
        ("Agência Brasil (EBC) — arquivamento local", "arquivamento web",
         "Cópia de matéria que ancora registro só por URL. Preserva a evidência contra link rot. "
         "NÃO é fonte primária."),
    "Fontes/04_T+1_Resposta-institucional/STF_AP-2668-QO_Acordao_2025-05-14.pdf":
        ("STF — redir.stf.jus.br", "oficial", "Questão de ordem preliminar."),
    "Fontes/03_T0_8-de-janeiro/GDF-SSP_Relatorio-Interventor-Federal_Cappelli_2023-01-27.pdf":
        ("Espelho jornalístico — Poder360", "espelho", "Traz cabeçalho e identificação oficiais, mas NÃO foi localizado em domínio oficial. Conclusões A-H, p. 53-60."),
    "Fontes/02_T-1_Articulacao/PGR_Denuncia_PET-12100_Nucleo-1_2025-02-18.pdf":
        ("Agência Brasil (EBC), assinada por Paulo Gustavo Gonet Branco", "oficial", "Chave de validação verificável em transparencia.mpf.mp.br/validacaodocumento."),
    "Fontes/01_Arco-judicial_2017-2021/TRF4_Revista-97_Acordao-ACr-5046512-94_2018-01-24.pdf":
        ("TRF-4 — trf4.jus.br/trf4/revistatrf4", "oficial", "Revista nº 97. Traz o dispositivo da sentença de Moro transcrito, p. 395."),
    # EIXO 16, criado em 20/10/2026 por encaminhamento do pesquisador: os dois
    # antecedentes do processo de impeachment que ele mandou catalogar.
    "Fontes/16_Antecedentes-impeachment_2014-2015/PMDB-FUG_Uma-Ponte-para-o-Futuro_2015-10-29.pdf":
        ("MDB-RS — mdb-rs.org.br/fl_adm/uploads/documentos", "oficial",
         "Documento programatico do PMDB, 19 folhas, que abre com 'UMA PONTE PARA O "
         "FUTURO / Brasilia, 29 de outubro de 2015' na folha 1 — conferido. Ancora "
         "PT-01B. PROVENIENCIA COM RESSALVA DECLARADA: a peca foi publicada pela "
         "Fundacao Ulysses Guimaraes, vinculada ao PMDB, e o caminho dela no sitio da "
         "fundacao (wp-content/uploads/2016/11/UMA-PONTE-PARA-O-FUTURO.pdf) devolve 404 "
         "em 20/10/2026 — devolve o HTML da pagina de erro, nao o PDF. A copia obtida e "
         "a hospedada pelo DIRETORIO ESTADUAL do partido no Rio Grande do Sul, que e "
         "o mesmo partido e nao o editor original. Nao e peca de Estado: e documento de "
         "partido, e a classe do registro diz isso."),
    "Fontes/16_Antecedentes-impeachment_2014-2015/TSE-noticias_2014-11-04_Auditoria-PSDB-Eleicoes-2014.md":
        ("TSE — tse.jus.br/comunicacao/noticias, capturado em navegador", "oficial",
         "Transcricao da noticia institucional do TSE sobre a sessao de 04/11/2014 que "
         "acolheu o pedido de auditoria do PSDB. Ancora PT-01A. NAO E O ACORDAO: o "
         "processo e AE 157804, declarado pelo proprio TSE no pe da pagina, e nao foi "
         "obtido. O portal BARRA CLIENTE AUTOMATIZADO NA BORDA — curl e WebFetch "
         "devolvem 403 Access Denied da Akamai (errors.edgesuite.net) e o arquivamento "
         "web devolveu 429 —, de modo que a captura foi em navegador comum, por "
         "extracao de texto. Nenhum captcha foi encontrado nem contornado. Sem "
         "paginacao: citar por estrutura interna (secao), como PT-19A e PT-03E."),
    "Fontes/16_Antecedentes-impeachment_2014-2015/TSE-noticias_2015-11-05_PSDB-nao-encontra-fraude.md":
        ("TSE — tse.jus.br/comunicacao/noticias, capturado em navegador", "oficial",
         "Transcricao da noticia institucional do TSE sobre a sessao de 05/11/2015, em "
         "que a Corte se manifesta sobre o relatorio final da auditoria do PSDB. Ancora "
         "PT-01A, e e a peca que fecha o evento: o Tribunal afirma que o documento do "
         "partido confirma que nenhuma evidencia de adulteracao foi encontrada. NAO E O "
         "RELATORIO: o processo e Pet 185520, declarado no pe da pagina, e o relatorio "
         "do PSDB nao esta no corpus. Mesma rota e mesmas ressalvas do arquivo irmao de "
         "2014."),
    "Fontes/01_Arco-judicial_2017-2021/TSE_RCand-0600903-50_Acordao_2018-09-01.html":
        ("TSE — Consulta Unificada PJe, consultaunificadapje.tse.jus.br", "oficial",
         "Inteiro teor do acórdão que indeferiu o registro de candidatura de Lula "
         "(RCand 0600903-50.2018.6.00.0000, rel. min. Barroso, 1º/09/2018). Ancora PT-03E. "
         "SERVIDO EM HTML, não em PDF: o parâmetro extensaoArquivo do endpoint só muda o "
         "Content-Type. Citar por estrutura interna (item da ementa, dispositivo), não por "
         "página. Obtido SEM captcha — o buscador de jurisprudência exige hCaptcha, este "
         "endpoint não."),
    "Fontes/01_Arco-judicial_2017-2021/STF_ADC-43-44-54_Acordao_2019-11-07.pdf":
        ("STF — redir.stf.jus.br", "oficial", "Constitucionalidade do art. 283 do CPP."),
    "Fontes/01_Arco-judicial_2017-2021/STF_ADC-43-MC_Acordao_2016-10-05.pdf":
        ("STF — redir.stf.jus.br", "oficial", "Medida cautelar de 2016, precedente da execução provisória."),
    "Fontes/01_Arco-judicial_2017-2021/STF_HC-152752_Acordao_2018-04-04.pdf":
        ("STF — redir.stf.jus.br", "oficial", "Denegação por 6x5."),
    "Fontes/01_Arco-judicial_2017-2021/STF_HC-164493_Acordao_Suspeicao-Moro_2021-03-23.pdf":
        ("STF — redir.stf.jus.br", "oficial", "2ª Turma reconhece a suspeição."),
    "Fontes/01_Arco-judicial_2017-2021/STF_HC-193726-AgR_Acordao_2021-04-15.pdf":
        ("STF — redir.stf.jus.br", "oficial", "Plenário confirma a anulação (8x3)."),
    "Fontes/01_Arco-judicial_2017-2021/STF_HC-193726-AgR-segundo_Acordao_2021-06-23.pdf":
        ("STF — redir.stf.jus.br", "oficial", "Plenário mantém o entendimento (7x4)."),
    "Fontes/07_NetLab-UFRJ/NetLab-UFRJ_Anuncios-golpistas-Meta-Ads_2023-02-07.md":
        ("NetLab UFRJ — transcrição de publicação web", "transcrição", "Relatório de laboratório universitário, NÃO revisado por pares."),
    "Fontes/07_NetLab-UFRJ/Doxa-IESP-UERJ_Manchetometro_Atos-golpistas-8-jan_2023-03.pdf":
        ("Doxa/IESP-UERJ — Manchetômetro", "laboratório",
         "Relatório temático mar/2023, 16 p. ANCORA PT-50A desde 16/08/2026, quando deixou de "
         "ser órfão. NÃO revisado por pares. Coleta via CrowdTangle, descontinuado pela Meta em "
         "14/08/2024 — dados não reproduzíveis. URL de origem não registrada: pendência."),
    "Fontes/05_Bibliografia-teorica/Livro_Process tracing.pdf":
        ("Bibliografia metodológica", "bibliografia", "Referencial de método, não corpus empírico."),
    "Fontes/05_Bibliografia-teorica/process-tracing-research-designs-a-practical-guide.pdf":
        ("Bibliografia metodológica", "bibliografia", "Referencial de método, não corpus empírico."),
    "Fontes/06_Lava-Jato-judicializacao-lawfare/bibliografia_eixo_lava-jato.csv":
        ("Levantamento próprio, verificado no CrossRef", "bibliografia",
         "20 referências, 18 com DOI confirmado. Instrumento de busca, não fonte de evento."),
    "Fontes/06_Lava-Jato-judicializacao-lawfare/bibliografia_comentada.md":
        ("Levantamento próprio", "bibliografia",
         "Comentário das 20 referências do eixo. Não é fonte de evento."),
    "Fontes/10_Democracia-Inabalada/STF_Gabinete-Moraes_Balanco-8-de-Janeiro_2026-04-29.pdf":
        ("STF — bucket oficial noticias-stf-wp-prd (S3)", "oficial",
         "Relatório do Gabinete do Min. Alexandre de Moraes, 29/04/2026, 15 p. Ancora PT-53 e "
         "PT-61. PEÇA GRÁFICA: números em gráficos vetoriais (AÇÕES PENAIS na p. 6; "
         "infográfico da p. 5) NÃO saem na camada de texto — exigem leitura visual."),
    "Fontes/10_Democracia-Inabalada/STF_Democracia-Inabalada_Ebook_28x28cm.pdf":
        ("STF — publicação oficial, ISBN 978-85-54223-50-2", "oficial",
         "Livro '8.1.2023: Democracia Inabalada', ago/2023, 210 p. Ancora PT-38. CÓPIA "
         "CONSOLIDADA em 16/08/2026: era duplicata byte-idêntica da que estava em "
         "03_T0_8-de-janeiro/, removida na mesma data (SHA-256 conferido). NÃO confundir com o "
         "balanço de abr/2026, que é documento distinto, nesta mesma pasta."),
    "Fontes/10_Democracia-Inabalada/PAGINA-CAMPANHA-catalogacao.md":
        ("Catalogação própria da página oficial da campanha", "catalogação",
         "Inventário das peças da campanha #DemocraciaInabalada (livro, documentário, 15 "
         "vídeos, 13 cards, folder) com URLs e termos de uso. Objeto de enquadramento, não "
         "fonte de evento."),
    "Fontes/10_Democracia-Inabalada/DOCUMENTARIO-catalogacao.md":
        ("Catalogação própria, a partir de metadados oficiais", "catalogação",
         "Ficha do documentário (57min01s, Rádio e TV Justiça, 30/08/2023) e sinopse oficial. "
         "NÃO é resumo de quem assistiu — a transcrição não foi obtida."),
    "Fontes/10_Democracia-Inabalada/STF_Democracia-Inabalada_Folder.pdf":
        ("STF — campanha #DemocraciaInabalada", "peça de divulgação",
         "Folder institucional, 6 p., SEM camada de texto (peça gráfica). Conteúdo lido por "
         "extração de imagem: capa com hashtag, citação da min. Rosa Weber, tríptico do "
         "Plenário (dez/2022 → jan/2023 destruído → fev/2023 restaurado) e assinatura do STF. "
         "Material de comunicação, não fonte de evento."),
    "Fontes/08_Imprensa-enquadramento/SciELO-Preprints_Drummond-Manginelli_Editoriais-8-jan_2023-10-09.pdf":
        ("SciELO Preprints — DOI 10.1590/SciELOPreprints.7040, CC-BY 4.0", "preprint",
         "Drummond (IESP-UERJ) e Manginelli (UFPR), postado em 09/10/2023. Análise temática e de "
         "enquadramento de 105 editoriais (Folha 34, Estadão 36, O Globo 35), 1 a 18/01/2023. "
         "NÃO revisado por pares — verificar publicação definitiva antes de citar. NÃO traz "
         "números de manifestantes: sustenta a frente de disputa discursiva, não o codebook."),
    # OS OITO DA MOBILIZATION, 28/10/2026. Nenhum deles ancora registro:
    # eles sustentam o APARATO e a redacao, e e por isso que precisam de
    # procedencia declarada aqui. A rota do registro e FECHADO nos oito --
    # `oa_status = closed` e zero depositos abertos, medido antes de pedir.
    "Fontes/05_Bibliografia-teorica/BROER-DUYVENDAK_Discursive-opportunities-feeling-rules_Mobilization-14-3_2009.pdf":
        ("Arquivo fornecido pelo pesquisador em 28/10/2026, pelo pedido dos oito da Mobilization", "literatura",
         "Estrutura de oportunidade discursiva com regras de sentimento. Serve a PT-07 e PT-50A pela pergunta de por que um evento e vivido como oportunidade. Lida integral; offset impressa = PDF + 336."),
    "Fontes/05_Bibliografia-teorica/JUNG_Disentangling-protest-cycles_Mobilization-15-1_2010.pdf":
        ("Arquivo fornecido pelo pesquisador em 28/10/2026, pelo pedido dos oito da Mobilization", "literatura",
         "Event-history analysis de ciclos de protesto. Corrobora a arquitetura de PT-01 -- a oportunidade opera na entrada -- e entrega um RIVAL para PT-62, que explica declinio por dois fatores internos. Lida integral; offset impressa = PDF + 24."),
    "Fontes/05_Bibliografia-teorica/BEISSINGER_Mechanisms-of-Maidan_Mobilization-16-1_2011.pdf":
        ("Arquivo fornecido pelo pesquisador em 28/10/2026, pelo pedido dos oito da Mobilization", "literatura",
         "Peso causal de mecanismos rivais para um ponto unico de um episodio contencioso. E o precedente publicado do procedimento do documento 11. Lida integral; offset impressa = PDF + 24."),
    "Fontes/05_Bibliografia-teorica/ALIMI-BOSI-DEMETRIOU_Relational-dynamics-processes-of-radicalization_Mobilization-17-1_2012.pdf":
        ("Arquivo fornecido pelo pesquisador em 28/10/2026, pelo pedido dos oito da Mobilization", "literatura",
         "Quatro arenas de interacao e quatro mecanismos de radicalizacao, com `object shift` entre eles. Serve a PT-06, PT-15 e PT-16. Lida integral; offset impressa = PDF + 6."),
    "Fontes/05_Bibliografia-teorica/SNOW-BENFORD-McCAMMON-HEWITT-FITZGERALD_Framing-perspective-25-anos_Mobilization-19-1_2014.pdf":
        ("Arquivo fornecido pelo pesquisador em 28/10/2026, pelo pedido dos oito da Mobilization", "literatura",
         "Balanco de 25 anos do alinhamento de quadros, pelos proprios autores. O ARQUIVO tem 24 folhas e o ARTIGO tem 23: a folha 24 e anuncio da editora, e a linha de copyright diz 23-45. Lida integral; offset impressa = PDF + 22."),
    "Fontes/05_Bibliografia-teorica/KRIESI-HUTTER-BOJAR_Contentious-episode-analysis_Mobilization-24-3_2019.pdf":
        ("Arquivo fornecido pelo pesquisador em 28/10/2026, pelo pedido dos oito da Mobilization", "literatura",
         "Contentious Episode Analysis. A peca que mais mexe no aparato: define o episodio contencioso pela interacao diadica, incorpora atores estatais por construcao, e declara que CEA complementa e nao substitui o process tracing. Lida integral; offset impressa = PDF + 250."),
    "Fontes/05_Bibliografia-teorica/ELLEFSEN_Unintended-consequences-of-escalated-repression_Mobilization-26-1_2021.pdf":
        ("Arquivo fornecido pelo pesquisador em 28/10/2026, pelo pedido dos oito da Mobilization", "literatura",
         "Tres resultados nao pretendidos da repressao escalada. Toca PT-15, PT-16 e PT-62, e cobra de PT-61 a separacao entre intencao e efeito. O arquivo traz marca de download nas 22 folhas. Lida integral; offset impressa = PDF + 86."),
    "Fontes/05_Bibliografia-teorica/CASTRO_Deterrence-or-defiance_Mobilization-30-4_2025.pdf":
        ("Arquivo fornecido pelo pesquisador em 28/10/2026, pelo pedido dos oito da Mobilization", "literatura",
         "Severidade e seletividade da repressao no ciclo chileno de 2019, em contexto democratico. E o rival mais duro para PT-62: tatica seletiva de alta severidade produziu mobilizacao, nao dissuasao. Chegou em duas copias e entrou a sem marca de download. Lida integral; offset impressa = PDF + 386."),
    "Fontes/05_Bibliografia-teorica/DE-VYDT-KETELAARS_Linking-consensus-to-action_Social-Movement-Studies-20-4_2020_postprint.pdf":
        ("Repositorio institucional IRUA, Universidade de Antuerpia "
         "(repository.uantwerpen.be/docstore/d:irua:939; handle 10067/1693430151162165141) -- "
         "POSTPRINT, a versao final do autor revisada por pares, em acesso aberto. "
         "OBTIDA EM 27/11/2026 PELA REMEDICAO DA CAMADA A: o cache de 13/10/2026 dava esta "
         "peca como `closed`, e a consulta ao vivo devolveu `green` com deposito em "
         "repositorio -- e a unica das 24 nao lidas que MELHOROU de acesso.", "literatura",
         "DE VYDT, Michiel; KETELAARS, Pauline. 'Linking consensus to action: does frame "
         "alignment amongst sympathizers lead to protest participation?'. Social Movement "
         "Studies, v. 20, n. 4, p. 439-458, 2020. DOI 10.1080/14742837.2020.1770071. "
         "SERVE A PT-07, pelo uso declarado na triagem da camada A: alinhamento de quadros "
         "entre simpatizantes e passagem a acao. E O TESTE EMPIRICO DE UMA PREMISSA QUE A "
         "LITERATURA DE ENQUADRAMENTO ASSUME: painel de survey sobre uma manifestacao na "
         "Belgica em 2016, N=2.646, comparando os componentes de quadro difundidos pelos "
         "organizadores com os de participantes e de NAO participantes simpatizantes. O "
         "resultado e indireto -- o alinhamento afeta a INTENCAO de participar, e a intencao "
         "e que afeta a participacao. "
         "NAO HA OFFSET A DECLARAR, E E A SEXTA VARIANTE DE ARMADILHA DE NUMERACAO DO "
         "CORPUS -- e de um tipo novo: HA TRES PAGINACOES EM JOGO E A DO PROPRIO DEPOSITO "
         "ESTA ERRADA. (1) o arquivo tem 29 folhas e NAO imprime numero de pagina no corpo; "
         "(2) a capa do repositorio declara `2020, p. 1-20`, que e a paginacao da PUBLICACAO "
         "ANTECIPADA; (3) a paginacao PUBLICADA e 439-458, medida no OpenAlex, que e a "
         "citavel. Entao nao basta dizer que o arquivo nao reproduz a paginacao publicada: "
         "ele CARREGA uma paginacao que nao e a publicada nem a dele. NADA PODE SER CITADO "
         "POR PAGINA a partir deste arquivo. "
         "COLETADA, LIDA EM PARTE -- o bloco de citacao e o resumo --, e declarada em "
         "data/estado_de_leitura.json. NAO ANCORA REGISTRO."),
}

# Arquivamento web: cópias de matérias que ancoram registros só por URL.
# Preservam a evidência contra link rot; NÃO são fonte primária.
for _arq in ["AgenciaBrasil_2018-04-07_Prisao-Curitiba_PT-03D.html",
             "AgenciaBrasil_2024-09_Obras-recuperadas_PT-38.html",
             "AgenciaBrasil_2025-11-22_Prisao-preventiva_PT-58.html",
             "AgenciaBrasil_2025-11-25_Cumprimento-pena_PT-58.html",
             "STF-noticias_Transferencia-Papuda_PT-59.html",
             "STF-noticias_Prisao-domiciliar_PT-60.html"]:
    PROCEDENCIA["Fontes/09_Arquivamento-web/" + _arq] = (
        "Arquivamento local da matéria original", "arquivamento web",
        "Cópia preservada contra link rot. NÃO é fonte primária: serve como evidência de que a "
        "notícia existiu e do que dizia.")

# PT-38 (10/12/2026): duas peças de imprensa de jan/2025, guardadas como EXTRAÇÃO DE
# DADOS (cifras e atribuição), não como transcrição. A rota declarada aqui é a que a
# checagem de procedência exige: sem ela, quem conferir esta pesquisa não as acharia.
PROCEDENCIA["Fontes/09_Arquivamento-web/Jurinews_2025-01-07_Prejuizo-STF_PT-38.md"] = (
    "Jurinews — jurinews.com.br, página capturada em 10/12/2026 fora do repositório; "
    "URL: https://jurinews.com.br/brasil/depredacao-do-8-de-janeiro-no-stf-gerou-prejuizo-de-r-12-milhoes-106-itens-sao-imensuraveis/",
    "extração de dados",
    "Redação, Jurinews, 07/01/2025, 16h30. Guarda só as cifras e a atribuição; o texto "
    "integral não é versionado. Relatório primário do STF não localizado.")
PROCEDENCIA["Fontes/09_Arquivamento-web/Correio-Braziliense_2025-01-08_Prejuizo-STF_PT-38.md"] = (
    "Correio Braziliense — edição impressa de 08/01/2025, p. A13; PDF da página capturado em "
    "10/12/2026 fora do repositório; URL: https://edicao.correiobraziliense.com.br/correiobraziliense/"
    "2025/01/08/0932d3/pdf/A13-CID-0801-DIG.pdf",
    "extração de dados",
    "Autoria não identificada no PDF capturado. Guarda só as cifras e a atribuição; o PDF não "
    "é versionado. Relatório primário do STF não localizado.")

# ACRESCENTADA EM 22/10/2026, rota (b) do item 76, por decisao do pesquisador. E
# a PRIMEIRA peca do eixo 09 que NAO e do setor publico -- as outras sete sao
# Agencia Brasil e noticias do STF -- e por isso entra de forma diferente: aqui
# nao ha copia do arquivo publicado, ha TRANSCRICAO dos trechos citados. A razao
# e de licenca: jornal comercial, e o remoto deste repositorio e publico.
PROCEDENCIA["Fontes/09_Arquivamento-web/"
            "Estadao_2021-03-08_Eduardo-Bolsonaro-nega-atuacao-Capitolio.md"] = (
    "Estadão — estadao.com.br, matéria de acesso livre em 22/10/2026 "
    "(HTTP 200, sem muro de assinatura)", "transcrição",
    "SCAPA, Raquel. 'Eduardo Bolsonaro nega atuação em ataque ao Congresso dos "
    "EUA'. Estadão, Internacional, 08/03/2021, de Jerusalém. URL citada por "
    "Lacerda (2022): internacional.estadao.com.br/noticias/geral,eduardo-"
    "bolsonaro-nega-atuacao-em-ataque-ao-congresso-dos-eua,70003641042 — "
    "redireciona para estadao.com.br/internacional/eduardo-bolsonaro-nega-"
    "atuacao-em-ataque-ao-congresso-dos-eua/. TRANSCRIÇÃO, não cópia: o HTML "
    "recuperado NÃO foi versionado, porque é jornal comercial e o remoto é "
    "público; o que entra são os trechos citados, com a referência completa. "
    "Ancora PT-08 por localizador estrutural. NÃO é fonte primária no sentido "
    "documental.",
)

# Sínteses geradas por sistema automatizado. Não são citáveis e não ancoram
# registro nenhum — servem como mapa de leitura e lista de DOIs a verificar.
# As contagens abaixo são DOIs distintos por arquivo, no critério de
# scripts/verificar_dois_sinteses.py, que as imprime a cada execução.
# Conferidas em 29/09/2026; a de Causal_mechanisms é 90, e o inventário de
# fontes trazia 89 por recontagem errada de 01/09.
for _nome, _dois in [("Process_tracing", 77), ("Causal_mechanisms_in_social_science", 90),
                     ("Political_Process_by_Charles_Tilly", 82),
                     ("Mobilization_structures", 76), ("Protest_cycle", 24),
                     ("Political_and_discursive_opportunities", 46),
                     ("Framing_process_and_alignment", 44)]:
    PROCEDENCIA["Fontes/05_Bibliografia-teorica/{}_LeapSpace.docx".format(_nome)] = (
        "LeapSpace — síntese gerada automaticamente", "não citável",
        "NÃO revisada por pares, sem autoria identificável. {} DOIs, verificados em "
        "29/09/2026 no CrossRef e na DataCite por scripts/verificar_dois_sinteses.py — ver "
        "data/processed/dois_sinteses_leapspace.csv, que registra também se o título declarado "
        "casa com o do DOI. Mapa de leitura, nunca citação.".format(_dois),
    )

# Diário Oficial do DF, coletado em 30/09/2026 pela tarefa 24: são a fonte dos
# atos que o anexo 14 do Relatório do Interventor apenas compila, e entraram
# porque a varredura do DODF contrariou a descrição do interventor.
PROCEDENCIA["Fontes/02_T-1_Articulacao/DODF-001_Decreto-01-01-2023_Nomeacao-Torres-SSPDF_2023-01-02.pdf"] = (
    "Diário Oficial do Distrito Federal — portal oficial dodf.df.gov.br", "oficial",
    "DODF nº 001, de 02/01/2023, 66 p. Seção II, p. 16: decreto de 1º/01/2023 que exonera "
    "Julio Danilo Souza Ferreira e nomeia Anderson Gustavo Torres secretário de Segurança "
    "Pública do DF, assinado por Ibaneis Rocha. Ancora PT-18A.",
)
PROCEDENCIA["Fontes/02_T-1_Articulacao/DODF-003_Decreto-03-01-2023_Ajudancia-de-Ordens-SSPDF_2023-01-04.pdf"] = (
    "Diário Oficial do Distrito Federal — portal oficial dodf.df.gov.br", "oficial",
    "DODF nº 003, de 04/01/2023, 66 p. Seção II, p. 35: decreto de 03/01/2023, ÚNICO ato de "
    "pessoal da SSP-DF publicado naquele dia — troca do Chefe da Ajudância de Ordens do "
    "Gabinete, que é apoio pessoal do secretário e não a estrutura de planejamento. Ancora a "
    "divergência registrada em PT-18A.",
)
# DODF 002: entrou em 13/12/2026, porque a conferência corrigiu a varredura de 30/09, que
# não achou os atos do decreto de 02/01/2023. Ainda não ancora registro.
PROCEDENCIA["Fontes/02_T-1_Articulacao/DODF-002_Decreto-02-01-2023_Cupula-SSPDF_2023-01-03.pdf"] = (
    "Diário Oficial do Distrito Federal — portal oficial dodf.df.gov.br", "oficial",
    "DODF nº 002, de 03/01/2023, 50 p. Seção II, p. 13: decreto de 02/01/2023 com seis atos da "
    "SSP-DF — nomeia Fernando de Sousa Oliveira secretário executivo e exonera Milton Rodrigues "
    "Neves; nomeia Marília Ferreira de Alencar e exonera George Estefani de Souza do Couto da "
    "Subsecretaria de Inteligência; nomeia Ricardo Borda D'Agua de Almeida Braga e exonera Heitor "
    "da Costa Antunes da Subsecretaria de Ensino e Gestão de Pessoas. Não ancora registro ainda; "
    "a ancoragem de PT-18A por este documento é decisão de codificação.",
)

# Cânone de mecanismos, acrescentado à mão em 29/09/2026: a triagem dos DOIs das
# sínteses (item 23 da agenda) mostrou que as obras de que o codebook toma o
# vocabulário — certificação, difusão, repertório, limiar — não estavam no corpus.
PROCEDENCIA["Fontes/05_Bibliografia-teorica/McADAM-TARROW-TILLY_Dynamics-of-Contention_Cambridge-2001.pdf"] = (
    "McAdam, Tarrow e Tilly — Cambridge University Press", "bibliografia",
    "McADAM, D.; TARROW, S.; TILLY, C. 'Dynamics of Contention'. Cambridge: CUP, 2001. "
    "ISBN 0-521-80588-0. DOI 10.1017/CBO9780511805431. 411 p. no PDF, com camada de texto. "
    "É a obra do vocabulário causal que o codebook usa; não ancora registro nenhum.",
)
# Acrescentada em 21/10/2026 PELO PESQUISADOR, que anexou o arquivo a conversa com
# a instrucao de copia-lo para o repositorio "para ficar como referencia". Fecha a
# lacuna que a frente F12 havia MEDIDO no dia anterior: nenhuma edicao de Beach e
# Pedersen estava no corpus, e a ancora metodologica declarada do projeto era a
# unica que nao se podia citar por folha. O obstaculo de OBTENCAO da rota (B) do
# ACRESCENTADA EM 11/12/2026: a obra de 2016, que NAO e a edicao de 2013. Lida em
# partes na mesma data; a leitura esta no registro de leitura e na secao 9 de
# docs/referencial/03_ADAPTACAO-METODOLOGICA.md.
PROCEDENCIA["Fontes/05_Bibliografia-teorica/BEACH-PEDERSEN_Causal-Case-Study-Methods_Michigan-2016.pdf"] = (
    "Arquivo enviado pelo autor ao pesquisador (origem declarada pelo pesquisador em "
    "13/12/2026, não verificada pela editora). Entregue na pasta raiz do projeto em "
    "11/12/2026 e movido para Fontes/ depois. Hash SHA-256 conferido com a cópia da raiz, "
    "já descartada.",
    "bibliografia",
    "BEACH, D.; PEDERSEN, R. B. 'Causal Case Study Methods: Foundations and Guidelines "
    "for Comparing, Matching, and Tracing'. Ann Arbor: The University of Michigan Press, "
    "2016. DOI 10.3998/mpub.6576809. 455 folhas de PDF, com camada de texto. PAGINAÇÃO MEDIDA EM "
    "11/12/2026 pelo rodapé de composição: offset ÚNICO de impressa = PDF − 8 nos capítulos "
    "conferidos (p. 7 na folha 15; p. 42 na 50; p. 269 na 277; p. 302 na 310; p. 338 na 346). "
    "SERVE A: categorização própria de métodos, variantes e testes; distinção entre explicar "
    "desfecho em congruência e em rastreio de processo.",
)
# item 72 deixa de existir; o de LEITURA permanece, e esta declarado.
PROCEDENCIA["Fontes/05_Bibliografia-teorica/BEACH-PEDERSEN_Process-Tracing-Methods_Michigan-2013.pdf"] = (
    "Arquivo fornecido pelo pesquisador, anexado à conversa em 21/10/2026",
    "bibliografia",
    "BEACH, D.; PEDERSEN, R. B. 'Process-Tracing Methods: Foundations and Guidelines'. "
    "Ann Arbor: The University of Michigan Press, 2013. 208 folhas de PDF, com camada "
    "de texto. PAGINAÇÃO MEDIDA EM 21/10/2026 pelo rodapé de composição do próprio "
    "arquivo: viii folhas de pré-textual em romano e o corpo em árabe da p. 1 à p. 200, "
    "com offset ÚNICO de impressa = PDF − 8 em todo o corpo — conferido folha a folha, "
    "sem exceção. É a ÂNCORA METODOLÓGICA declarada do projeto, e até 21/10/2026 era a "
    "única peça do referencial que não estava no corpus em nenhuma edição. ESTÁ NO "
    "CORPUS E NÃO ESTÁ LIDA: o que o codebook afirma dela continua vindo de citação "
    "colhida em Cunha e Araújo (2018) e em Ricks e Liu (2018), as duas lidas na fonte. "
    "Não ancora registro nenhum.",
)
PROCEDENCIA["Fontes/05_Bibliografia-teorica/TARROW_O-poder-em-movimento_Vozes-2009.pdf"] = (
    "Sidney Tarrow — tradução brasileira, Editora Vozes", "bibliografia",
    "TARROW, S. 'O poder em movimento: movimentos sociais e confronto político'. Trad. Ana "
    "Maria Sallum. Petrópolis: Vozes, 2009. ISBN 978-85-326-3828-1. Original: 'Power in "
    "movement'. 162 p. no PDF, digitalização em duas páginas por folha e SEM camada de "
    "texto — conferir_paginas.py não o lê. Não ancora registro nenhum.",
)
# Acrescentada em 30/09/2026 pelo pesquisador. É a obra-contêiner de boa parte dos
# 411 DOIs das sínteses: 434 verbetes com DOI próprio, o que a torna a fonte que
# permite ler na fonte os verbetes da camada A sem passar por muro de editor.
PROCEDENCIA["Fontes/05_Bibliografia-teorica/SNOW-DELLA-PORTA-KLANDERMANS-McADAM_Wiley-Blackwell-Encyclopedia-of-Social-and-Political-Movements_2013.pdf"] = (
    "Snow, della Porta, Klandermans e McAdam (orgs.) — Wiley-Blackwell", "bibliografia",
    "SNOW, D. A.; DELLA PORTA, D.; KLANDERMANS, B.; McADAM, D. (Orgs.). 'The "
    "Wiley-Blackwell Encyclopedia of Social and Political Movements'. Oxford: Blackwell, "
    "2013. 1.638 p. no PDF, com camada de texto; 434 verbetes com DOI impresso no rodapé. "
    "ATENÇÃO AO IDENTIFICADOR: o rodapé imprime o prefixo do ISBN impresso "
    "(10.1002/9781405198431.wbespmNNN), que retorna 404 no CrossRef; o registrado é o do "
    "ISBN eletrônico (10.1002/9780470674871.wbespmNNN). Não ancora registro nenhum.",
)

# ARQUIVADAS EM 08/10/2026 (quinta rodada), por decisão do pesquisador: as três
# peças da camada A que estavam LIDAS desde 30/09 **sem arquivo no corpus** e por
# isso não podiam ancorar página. Com elas, as 7 peças lidas da camada A passam a
# ter arquivo, e o estado `lida` deixa de divergir de `lida-e-arquivada`.
#
# TRÊS ROTAS DIFERENTES, e cada uma ensina uma coisa:
#  - COLLIER saiu da página do DEPARTAMENTO DO AUTOR em Berkeley. A Cambridge Core
#    oferece o PDF de graça (0,13 MB) e o navegador real o alcança, mas devolve
#    **429** a cliente que não é navegador — e 429 é limite de taxa, não recusa.
#    A planilha do projeto guardava um slug de URL que a página não usa mais.
#  - MAYNTZ saiu da **API REST** do MPG.PuRe. A página do item está atrás do
#    **Anubis**, o mesmo desafio de prova-de-trabalho da OpenEdition (403 com
#    "Making sure you're not a bot!"), e a API responde 200 em JSON.
#  - GONZÁLEZ-BAILÓN et al. saiu do PDF aberto da Nature, em uma chamada.
#
# E UMA ARMADILHA DE NUMERAÇÃO QUE SE REPETE COM AUTOR NOVO: *Scientific Reports*
# pagina por NÚMERO DE ARTIGO (1:197), como a MDPI — não há paginação impressa de
# fascículo. Aqui é mais sutil que no caso da MDPI, porque o rodapé corrente **traz
# um número** ("SCIENTIFIC REPORTS | 1 : 197 | DOI: 10.1038/srep00197 3"), que
# parece fólio e é contagem interna do artigo. Impressa = PDF, 1 a 7.
PROCEDENCIA["Fontes/05_Bibliografia-teorica/COLLIER_Understanding-process-tracing_PS-44-4_2011.pdf"] = (
    "Página do Departamento de Ciência Política de Berkeley, do próprio autor — "
    "arquivada em 08/10/2026. LIDA desde 30/09", "bibliografia",
    "COLLIER, David. 'Understanding Process Tracing'. PS: Political Science & Politics, "
    "v. 44, n. 4, p. 823-830, 2011. DOI 10.1017/S1049096511001429 "
    "| PÁGINA IMPRESSA = PDF + 822 (PDF p. 1 = impressa 823), MEDIDO: o rodapé corrente "
    "traz 'PS • October 2011' com o fólio, e a p. 1 traz o DOI. 8 páginas "
    "| SERVE A: PT-28 (hoop test) e à atribuição dos quatro testes, que é cobrança aberta "
    "da tarefa 19. A nota da tabela 1 diz que os testes são 'adapted from Bennett (2010, "
    "210), who builds on categories formulated by Van Evera (1997, 31-32)', e o projeto os "
    "atribuía a Beach e Pedersen (2019) — **ATRIBUIÇÃO CORRIGIDA EM 10/10/2026**, pela "
    "quinta cobrança da tarefa 19, em seis lugares: os testes são de Van Evera (1997, "
    "p. 31-32), na formulação de Bennett (2010, p. 210) e na apresentação de Collier "
    "(2011, p. 825, tabela 1), que é a usada por este projeto, inclusive o nome hoop "
    "test. Cunha e Araújo (2018, p. 91 impressa) CONVERGEM: dizem que Van Evera deriva "
    "os quatro testes. O que a agenda lia como divergência entre fontes era uma lista "
    "de referência entre parênteses tomada por reivindicação de autoria "
    "| DUAS ARMADILHAS DE EXTRAÇÃO: (1) **parênteses saem como ~ e !** em parte do "
    "arquivo — a nota da tabela extrai como 'adapted from Bennett ~2010, 210!' —, com "
    "16 ocorrências de ~ contra 111 parênteses normais, concentradas na nota da tabela "
    "1 e em itens alfabéticos; quem transcrever com parênteses NÃO casa na conferência, "
    "e quem transcrever da extração escreve o til. (2) LIGADURA ﬁ e espaços colapsados: "
    "o arquivo traz 'conﬁrmordisconﬁrm' e 'UnderstandingProcessTracing' — normalizar "
    "antes de afirmar ausência de termo.",
)
PROCEDENCIA["Fontes/05_Bibliografia-teorica/MAYNTZ_Mechanisms-in-the-analysis-of-social-macro-phenomena_PSS-34-2_2004.pdf"] = (
    "API REST do MPG.PuRe (Max Planck), componente de texto integral — arquivada em "
    "08/10/2026. LIDA desde 30/09", "bibliografia",
    "MAYNTZ, Renate. 'Mechanisms in the Analysis of Social Macro-Phenomena'. Philosophy of "
    "the Social Sciences, v. 34, n. 2, p. 237-259, 2004. DOI 10.1177/0048393103262552 "
    "| PÁGINA IMPRESSA = PDF + 236 (PDF p. 1 = impressa 237), MEDIDO. 23 páginas "
    "| SERVE A: a objeção metodológica mais séria que o projeto registrou — Mayntz adota "
    "mecanismo como processo RECORRENTE, e o codebook nomeia mecanismo em episódio único. "
    "É a peça de que saem as transcrições já citadas na agenda, e agora com arquivo para "
    "conferir página. Não ancora registro.",
)
PROCEDENCIA["Fontes/05_Bibliografia-teorica/GONZALEZ-BAILON-BORGE-HOLTHOEFER-RIVERO-MORENO_Dynamics-of-protest-recruitment-through-an-online-network_Scientific-Reports-1_2011.pdf"] = (
    "PDF aberto da Nature — arquivada em 08/10/2026. LIDA desde 30/09", "bibliografia",
    "GONZÁLEZ-BAILÓN, Sandra; BORGE-HOLTHOEFER, Javier; RIVERO, Alejandro; MORENO, Yamir. "
    "'The Dynamics of Protest Recruitment through an Online Network'. Scientific Reports, "
    "v. 1, art. 197, 2011. DOI 10.1038/srep00197. CC BY-NC-SA "
    "| SEM PAGINAÇÃO IMPRESSA DE FASCÍCULO: a revista pagina por número de artigo, e o "
    "rodapé corrente traz um número que é contagem interna do artigo, não fólio. "
    "Impressa = PDF, 1 a 7 "
    "| SERVE A: PT-19 e PT-12A, e toca DUAS cobranças da tarefa 19 — o modelo de limiar de "
    "PT-29 (o artigo trata de CONTÁGIO COMPLEXO e da posição de rede dos participantes "
    "iniciais) e a tipificação de PT-12A. LIMITE DURO: o caso é a ESPANHA de maio de 2011, "
    "não o Brasil — entraria como âncora comparada, na posição de Chen, Lukito e Koo em "
    "PT-08, nunca como âncora do caso. "
    "| ATRIBUIÇÃO CORRIGIDA EM 08/10/2026: o projeto chamava a peça de 'Borge-Holthoefer et "
    "al.', que é o SEGUNDO autor. A folha de título traz González-Bailón à frente, e são "
    "QUATRO autores.",
)

# ARQUIVADA EM 13/10/2026, TAREFA 17 — e e a unica peca que a rodada de leitura na
# fonte da camada A rendeu: UMA das 26 pendentes. As outras 25 ficaram, e o motivo
# e de acesso: quatro devolvem 403 (Oxford, SAGE duas vezes, Wiley) e 22 nao tem
# deposito aberto em lugar algum.
#
# A ROTA ENSINA O QUE O PROJETO JA SABIA E NAO HAVIA APLICADO AQUI: a peca aparece
# no OpenAlex como OURO, com PDF da Wiley que devolve 403 — e o arquivo estava em
# OUTRO CAMPO do mesmo registro, `locations`, que lista TODOS os depositos e nao so
# o melhor. Foi assim que Mayntz apareceu no MPG.PuRe em 08/10; a diferenca e que
# para os PENDENTES esse campo nunca havia sido consultado.
#
# QUATRO DIVERGENCIAS QUE SO A ABERTURA DO ARQUIVO MOSTROU, e tres delas repetem
# padrao do projeto: sao TRES autores e a planilha da camada A nomeava zero (como
# em Chen, Lukito e Koo e em Gonzalez-Bailon et al.); o volume e a 2a edicao de
# 2019 e a triagem registrou 2018; o OpenAlex chama o deposito de
# `submittedVersion` e a folha de capa diz FINAL PUBLISHED VERSION — divergencia
# que, pela primeira vez, e a FAVOR do projeto; e a licenca nao e CC.
PROCEDENCIA["Fontes/05_Bibliografia-teorica/SNOW-VLIEGENTHART-KETELAARS_The-framing-perspective-on-social-movements_Wiley-Blackwell-Companion-2ed_2019.pdf"] = (
    "UvA-DARE / pure.uva.nl — achada pelo campo `locations` do OpenAlex", "bibliografia",
    "SNOW, David A.; VLIEGENTHART, Rens; KETELAARS, Pauline. 'The Framing Perspective on "
    "Social Movements: Its Conceptual Roots and Architecture'. In: SNOW, D. A.; SOULE, S. "
    "A.; KRIESI, H.; McCAMMON, H. J. (Orgs.). 'The Wiley Blackwell Companion to Social "
    "Movements'. 2. ed. Wiley Blackwell, 2019, cap. 22, p. 392-410. "
    "DOI 10.1002/9781119168577.ch22. 20 p. no PDF, com camada de texto. Impressa = PDF + 390 "
    "(a p. 1 do PDF e a folha de capa do deposito). "
    "| LICENCA, e ela NAO e CC: a folha de capa declara 'Article 25fa Dutch Copyright Act' — "
    "a emenda Taverne, que autoriza o deposito —, e diz que nao e permitido distribuir o "
    "texto 'other than for strictly personal, individual use'. Uso pessoal de pesquisa esta "
    "autorizado; REDISTRIBUIR nao esta, e por isso a peca e RESERVADA no manifesto e a "
    "exportacao de aparato a exclui por construcao. O OpenAlex declara a peca OURO: segundo "
    "caso, depois de Rich (2021), em que o erro esta no REGISTRO de acesso aberto, e o "
    "primeiro em que o texto e alcancavel mas nao redistribuivel. "
    "| SERVE A: PT-07, e e o que da ao marco teorico declarado do codebook — Framing (Snow e "
    "Benford, 2000) — a sua primeira leitura na fonte. O balanco de 2000 segue FECHADO e NAO "
    "LIDO, e ter lido este capitulo nao autoriza cita-lo: citar tese conferida apenas na "
    "citacao de terceiro e o modo de falha que este projeto nomeia.",
)

# O MANIFESTO DO CORPUS, gerado pela tarefa 15 em 13/10/2026. Nao e fonte: e o
# que torna esta pesquisa verificavel SEM redistribuir o corpus, porque 27 das 40
# pecas de literatura nao podem ser redistribuidas -- duas declaram todos os
# direitos reservados no proprio arquivo, e entre as 25 sem declaracao estao
# livros da Cambridge, da Wiley-Blackwell, da Vozes e da Companhia das Letras.
PROCEDENCIA["Fontes/MANIFESTO-CORPUS.csv"] = (
    "Gerado por scripts/gerar_manifesto_corpus.py — não é fonte", "aparato",
    "Manifesto do corpus: caminho, SHA-256, páginas, bytes, classe de licença lida "
    "NO arquivo e rota de obtenção, peça por peça. Serve a dois propósitos. (1) "
    "VERIFICABILIDADE SEM REDISTRIBUIÇÃO: quem quiser conferir uma âncora obtém a "
    "peça pela rota declarada, compara o SHA-256 e abre a página — o corpus não "
    "precisa ir a remoto público, e não vai. (2) DETECÇÃO DE CORRUPÇÃO SILENCIOSA: "
    "um PDF que mude de bytes sem mudar de nome quebraria toda âncora que dependa "
    "dele, e até 13/10/2026 nada acusava; a checagem 8 de verificar_integridade.py "
    "compara corpus e manifesto peça por peça. Regere com "
    "python scripts/gerar_manifesto_corpus.py",
)

# Antecedente teórico do projeto. Não ancora registro nenhum e não é fonte de
# evento: é a obra de que a pesquisa parte, incorporada em 19/08/2026.
PROCEDENCIA["Fontes/11_Tese-doutorado/PACCELLI_Tese-doutorado_UFJF_2024.docx"] = (
    "Tese de doutorado do pesquisador — UFJF/PPGCSO", "bibliografia",
    "PACCELLI, Gustavo. 'Estruturas de mobilização e Oportunidades Políticas: análise dos "
    "ciclos de protestos no Brasil contemporâneo'. UFJF, Programa de Pós-Graduação em "
    "Ciências Sociais, 2024. Orientação: Christiane Jalles de Paula. Analisa três ciclos "
    "(1992, 2013, 2015) pela interação entre estruturas de mobilização e oportunidades "
    "políticas e discursivas; a última seção substantiva trata da entrada dos movimentos de "
    "direita. É o antecedente teórico do projeto e a origem do par analítico adotado — "
    "inclusive de Koopmans & Olzak (2004) sobre oportunidades discursivas e violência de "
    "extrema-direita. NÃO é fonte de evento e não deve ancorar registro do codebook.",
)

# Literatura da camada T-1 conjuntural, incorporada em 04/10/2026 pela tarefa 14.
# São o PRIMEIRO caso no corpus de peça que é literatura secundária E ancora
# registro: até aqui, quem ancorava era documento oficial, e teoria não ancorava
# nada. Por isso o eixo 12 fica FORA da contagem documental em
# verificar_integridade.py, ao lado do eixo 05 — o número de "documentos oficiais"
# não pode crescer porque entrou artigo de revista.
#
# A NUMERAÇÃO DA REVISTA NÃO COINCIDE COM A DO PDF em nenhum dos quatro, e
# `fonte_pagina` guarda a do PDF, que é a que conferir_paginas.py abre. O
# deslocamento vai declarado aqui, item por item, porque é o que permite
# converter a âncora em citação publicável.
# A ORIGEM entrou como quinto campo em 04/10/2026, na segunda rodada da tarefa 14:
# as quatro primeiras peças vieram todas da mesma pasta do pesquisador, e a origem
# estava fixa no código. As três que entraram depois vêm de três lugares distintos,
# e de onde veio a peça é parte da proveniência, não detalhe de coleta.
_PASTA = "Pasta de textos de ação coletiva do pesquisador — artigo revisado por pares"
for _arq, _ref, _desloc, _nota, _orig in [
    ("TATAGIBA_Ciclos-de-protestos-e-democracia_Politica-e-Sociedade-28_2014.pdf",
     "TATAGIBA, Luciana. '1984, 1992 e 2013. Sobre ciclos de protestos e democracia no "
     "Brasil'. Política & Sociedade, Florianópolis, v. 13, n. 28, p. 35-62, set./dez. 2014. "
     "DOI 10.5007/2175-7984.2014v13n28p35",
     "p. da revista = p. do PDF + 34",
     "SEM CAMADA DE TEXTO — é digitalização. Lido por renderização a 170 dpi, a mesma "
     "técnica usada nos dois gráficos vetoriais do balanço do STF. As transcrições deste "
     "documento estão em EXCECOES de conferir_paginas.py, com o motivo. Ancora PT-01.",
     _PASTA),
    ("TATAGIBA-GALVAO_Protestos-no-Brasil-em-tempos-de-crise_Opiniao-Publica-25-1_2019.pdf",
     "TATAGIBA, Luciana; GALVÃO, Andreia. 'Os protestos no Brasil em tempos de crise "
     "(2011-2016)'. Opinião Pública, Campinas, v. 25, n. 1, p. 63-96, jan./abr. 2019. "
     "DOI 10.1590/1807-0191201925163",
     "p. da revista = p. do PDF + 62",
     "Análise de eventos de protesto sobre a Folha de S.Paulo: 1.285 eventos entre "
     "1/1/2011 e 31/8/2016. Ancora PT-01, PT-02 e PT-03.",
     _PASTA),
    ("PINTO_Trajetoria-discursiva-das-manifestacoes-de-rua_Lua-Nova-100_2017.pdf",
     "PINTO, Céli Regina Jardim. 'A trajetória discursiva das manifestações de rua no "
     "Brasil (2013-2015)'. Lua Nova, São Paulo, n. 100, p. 119-153, 2017. "
     "DOI 10.1590/0102-119153/100",
     "p. da revista = p. do PDF + 118",
     "Ancora PT-01 e PT-02. É a peça que documenta, na p. 150, faixas por intervenção "
     "militar e o movimento 'SOS Forças Armadas' já em março de 2015.",
     _PASTA),
    ("ALONSO_Repertorio-segundo-Charles-Tilly_Sociologia-e-Antropologia-2-3_2012.pdf",
     "ALONSO, Angela. 'Repertório, segundo Charles Tilly: história de um conceito'. "
     "Sociologia & Antropologia, Rio de Janeiro, v. 2, n. 3, p. 21-41, 2012",
     "p. da revista = p. do PDF + 20",
     "ATENÇÃO: NÃO é a 'Alonso (2017)' que PT-01 e PT-02 citavam — essa nunca esteve no "
     "corpus. Ancora PT-02 pela história do conceito de repertório.",
     _PASTA),
    # As três abaixo entraram em 04/10/2026, na SEGUNDA rodada da tarefa 14, e são
    # as que sustentam a leitura de continuidade entre 2013 e 2015-2016.
    ("KUNRATH-SILVA_Apropriacao-conservadora-do-ciclo-de-protestos_Lusotopie-17-1_2018.pdf",
     "SILVA, Marcelo Kunrath. 'A apropriação conservadora do ciclo de protestos de 2013: "
     "rumo aos protestos anti-Dilma?'. Lusotopie, v. 17, n. 1, p. 88-111, 2018. "
     "DOI 10.1163/17683084-12341713",
     "NÃO HÁ OFFSET: a edição eletrônica da OpenEdition não reproduz a paginação impressa "
     "88-111. A unidade citável é o PARÁGRAFO (§), numerado pela própria OpenEdition; "
     "`fonte_pagina` guarda, como sempre, a página do PDF",
     "CAMADA DE TEXTO PRESENTE E ERRADA — a fonte Gentium-Book-Basic vem com CMap "
     "defeituoso: o código de cada glifo é o ASCII menos 29. PyPDF2 e PyMuPDF devolvem "
     "sopa de letras, e uma busca ingênua 'prova' que o artigo não diz nada. "
     "conferir_paginas.py desfaz o deslocamento span por span (_desloca), porque as outras "
     "fontes do mesmo arquivo saem corretas. É a peça que NOMEIA o mecanismo de PT-02: a "
     "apropriação em causa não é de recursos nem de estruturas, é de um repertório (§ 15). "
     "Ancora PT-01 e PT-02.",
     "OpenEdition (journals.openedition.org/lusotopie/2568) — acesso aberto, "
     "artigo revisado por pares"),
    ("KUNRATH-SILVA_Ciclo-de-protestos-de-2013-objeto-de-disputa_Desigualdade-e-Diversidade-23_2023.pdf",
     "SILVA, Marcelo Kunrath. 'Ciclo de protestos de 2013: contribuições do campo de estudos "
     "de movimentos sociais e protesto para a análise de um objeto de disputa'. Desigualdade "
     "& Diversidade, n. 23, p. 57-90, 2023. DOI 10.17771/PUCRio.DDCIS.64184",
     "p. da revista = p. do PDF + 56",
     "É a PRIMEIRA peça do corpus que liga o ciclo de protestos a Bolsonaro e ao "
     "intervencionismo militar, na p. 86 impressa — e é por isso que PT-04 deixou de ser "
     "contextual. Ancora PT-01, PT-03 e PT-04.",
     "Maxwell PUC-Rio (maxwell.vrac.puc-rio.br/64184) — acesso aberto, "
     "artigo revisado por pares"),
    ("ALONSO_Treze-a-politica-de-rua-de-Lula-a-Dilma_Companhia-das-Letras_2023.pdf",
     "ALONSO, Angela. Treze: a política de rua de Lula a Dilma. São Paulo: Companhia das "
     "Letras, 2023. ISBN 978-85-3593-492-2",
     "NÃO HÁ OFFSET A DECLARAR PORQUE NÃO HÁ PAGINAÇÃO IMPRESSA: é edição digital, sem "
     "número de página de papel e sem rótulos de página no PDF. 'p. 219' é a página do PDF, "
     "e quem conferir na edição em papel não encontrará o mesmo número. Esta é a terceira "
     "variante de armadilha de numeração do eixo 12",
     "Livro acadêmico, não artigo: tem capítulo de método ('História de uma pesquisa') e "
     "lista de fontes primárias. Entra como literatura secundária, como os demais do eixo. "
     "É a peça que dá o ATOR — o 'campo patriota', presente em junho de 2013 e então não "
     "reconhecido como ator político. Ancora PT-01, PT-02, PT-03 e PT-04.",
     "Exemplar fornecido pelo pesquisador em 04/10/2026 — livro de editora comercial"),
    ("ALONSO_Reaccion-patriota-en-Brasil_Poblacion-y-Sociedad-28-2_2021.pdf",
     "ALONSO, Angela. 'La reacción patriota en Brasil'. Población & Sociedad, v. 28, n. 2, "
     "p. 8-28, jul-dez 2021. DOI 10.19137/pys-2021-280202",
     "p. da revista = p. do PDF + 5 — MEDIDO em tres folhas: a folha 10 imprime 15, a 21 "
     "imprime 26 e a 23 imprime 28. As FOLHAS 1 e 2 sao capa da Redalyc, nao do artigo",
     "A MAIOR BASE DE EVENTOS DE QUALQUER PECA DESTE CORPUS, e por isso ela entra: Base de "
     "Eventos de Protesto com 1.399 eventos em 287 cidades brasileiras entre 2013 e 2016, "
     "com 36 variaveis, mais Base de Associacoes Civis e Agrupamentos Politicos com 389 "
     "atores coletivos ativos desde 2011, com 42 variaveis (p. 32 impressa; a fonte e a "
     "Folha de S. Paulo completada por G1, Estado de S. Paulo e outros). E DECLARA O MARCO: "
     "'la perspectiva teorica de la politica contenciosa desarrollada por McAdam, Tarrow y "
     "Tilly (2001)'. A TESE CONTRARIA a datacao das outras duas pecas do corpus sobre o "
     "mesmo ponto: 'no hubo una irrupcion subita de una nueva derecha en Brasil', e os "
     "movimentos de reacao a reformas se manifestam DESDE O INICIO DA REDEMOCRATIZACAO, com "
     "aceleracao em 2003 -- contra 2007 de TATAGIBA, TRINDADE e TEIXEIRA e 2006 de ROCHA. "
     "E e a peca que nomeia o conceito sob o qual a literatura brasileira MEDE o que Meyer e "
     "Staggenborg chamam de contramovimento: 'movimientos de reaccion a reformas "
     "(Hirshman, 1991)' -- grafado assim, sem o c, no original. Medido no artigo: "
     "contramovimiento 0, spin-off 0, abeyance 0, repert 1, ciclo de protesta 5. "
     "NAO ANCORA REGISTRO. Lida em PARTE, declarada em data/estado_de_leitura.json",
     "Redalyc (redalyc.org/journal/3869/386971258002) — acesso aberto, artigo revisado por "
     "pares. ATENCAO: TRES buscadores desta pesquisa atribuiram este MESMO PDF a tres "
     "autores diferentes — Alonso, Kunrath Silva e Quiroga — e so a leitura resolveu. O URL "
     "estava no mapa da pesquisa desde a rodada 0 SEM AUTORIA, listado apenas como o termo "
     "'irrupcao subita'"),
    ("GOLD-PENA_Rise-of-the-contentious-right_LAPS-63-3_2021_versao-aceita.md",
     "GOLD, Tomás; PEÑA, Alejandro M. 'The Rise of the Contentious Right: Digitally "
     "Intermediated Linkage Strategies in Argentina and Brazil'. Latin American Politics and "
     "Society, v. 63, n. 3, p. 93-118, 2021. DOI 10.1017/lap.2021.23",
     "NAO HA OFFSET A DECLARAR, E O MOTIVO E O PIOR DOS QUATRO DO EIXO: a paginacao "
     "publicada EXISTE e e citavel (93-118), e este arquivo NAO A REPRODUZ, porque e a "
     "VERSAO ACEITA do autor. NADA PODE SER CITADO POR PAGINA a partir dele. A unidade e o "
     "arquivo inteiro, que e o que ancora nao-PDF significa aqui: paginas 0 no manifesto",
     "ENTRA COMO ANCORA NAO-PDF porque o publicado esta atras do Cambridge, que devolveu "
     "429 ao script duas vezes, e o que o White Rose distribui aberto e .docx -- extensao "
     "que `texto_integral` nao sabe ler. Convertida para Markdown por `ebook-convert` em "
     "08/11/2026, com cabecalho declarando a natureza do arquivo, como o eixo 09 faz com "
     "transcricao. E PROCESS TRACING DUPLO, e e por isso que interessa a este projeto -- "
     "grafado `process-tracing`, com hifen, 4 ocorrencias; a sonda sem hifen devolveu zero "
     "e o zero era falso. MAS NAO TESTA OS TRES CONCEITOS que a busca procurava: medido no "
     "arquivo, countermovement 0, spin-off 0, abeyance 0. Conceitua a relacao partido-"
     "protesto como vinculacao partidaria por intermediacao digital. NAO ANCORA REGISTRO",
     "White Rose (eprints.whiterose.ac.uk/164974) — versao aceita em acesso aberto. A "
     "ORDEM DE AUTORIA foi conferida pelo DOI, porque a pagina do repositorio lista "
     "'Peña e Gold' e o registro da revista da Gold primeiro"),
    ("KUNRATH-SILVA-MAZZILLI-PEREIRA_Movimentos-e-contramovimentos-sociais_"
     "Revista-Brasileira-de-Sociologia-8-20_2020.pdf",
     "SILVA, Marcelo Kunrath; PEREIRA, Matheus Mazzilli. 'Movimentos e contramovimentos "
     "sociais: o caráter relacional da conflitualidade social'. Revista Brasileira de "
     "Sociologia, v. 8, n. 20, p. 26-49, set-dez 2020. DOI 10.20336/rbs.647",
     "p. da revista = p. do PDF + 25 — MEDIDO em três folhas: a folha 2 imprime 27, a 7 "
     "imprime 32 e a 24 imprime 49; a folha 1 não traz número, como é usual na abertura",
     "NÃO ANCORA REGISTRO, e não entrou para ancorar: são DUAS ocorrências de '2013' no "
     "artigo inteiro — é teoria do conceito, não análise do ciclo. É a TERCEIRA peça do "
     "mesmo autor no eixo, e a que MONTA o conceito que as outras duas aplicam: 154 "
     "ocorrências de 'contramovimento', com Meyer e Staggenborg citados sete vezes, Zald "
     "seis e Useem três. Traz o CENSO do conceito na região — nove produções, contadas por "
     "busca em repositórios de periódicos e de teses (p. 32 impressa) —, e nenhuma das nove "
     "é sobre o ciclo de 2013. A nota 5 da mesma folha é a ressalva dos próprios autores a "
     "esse número, e fica registrada porque negativa sem predicado é negativa falsa. "
     "Lida em PARTE: duas folhas de 24, declaradas em data/estado_de_leitura.json",
     "Revista Brasileira de Sociologia (rbs.sbsociologia.com.br) — acesso aberto, artigo "
     "revisado por pares. Achada em 08/11/2026 pela CADEIA DE CITAÇÃO, entre os citantes de "
     "Meyer e Staggenborg (1996); a busca por termo não a devolveu em duas rodadas, porque "
     "'contramovimento' em português é termo de biomecânica — 'salto com contramovimento'"),
    ("RUIBAL_Movilizacion-y-contra-movilizacion-legal_"
     "Politica-y-gobierno-22-1_2015.pdf",
     "RUIBAL, Alba M. 'Movilización y contra-movilización legal: propuesta para su análisis "
     "en América Latina'. Política y gobierno, v. XXII, n. 1, p. 175-198, I semestre de "
     "2015",
     "p. da revista = p. do PDF + 174 — MEDIDO em quatro folhas: a folha 1 imprime 175, a 2 "
     "imprime 176, a 10 imprime 184 e a 24 imprime 198. A folha 1 TRAZ número, diferente de "
     "KUNRATH SILVA e MAZZILLI PEREIRA (2020), cuja folha de abertura não traz",
     "NÃO ANCORA REGISTRO, e entrou por outra razão: é a peça que NOMEIA A ARENA em que o "
     "conceito de contramovimento foi operado na América Latina, e a arena NÃO é a rua. "
     "Propõe, literalmente no resumo em inglês (p. 175), 'the use of the terms "
     "counter-movement and counter-legal mobilization for the study of collective action "
     "and legal strategies developed by conservative sectors'. MEDIDO no arquivo: é a peça "
     "de MAIOR densidade de Meyer e Staggenborg de todo o censo de nove obras que KUNRATH "
     "SILVA e MAZZILLI PEREIRA (2020) levantam — 15 ocorrências de Meyer e 11 de "
     "Staggenborg — e tem ZERO ocorrências de '2013'. É a obra 7 das 9 do censo, e o censo "
     "foi ao arquivo em 16/11/2026: oito das nove obtidas, e 'junho de 2013' tem ZERO "
     "ocorrências nas oito, nas três grafias (pt, es, en). ARMADILHA DE GRAFIA DECLARADA, "
     "porque a sonda errada já mordeu este projeto em GOLD e PEÑA: a forma SEM hífen devolve "
     "0 e a forma COM hífen devolve 44 — o espanhol escreve 'contra-movimiento' e "
     "'contra-movilización'. E a peça é parte da tese de doutorado da autora no Instituto "
     "Universitário Europeu, declarada por ela na nota de autoria da folha 1. Lida em "
     "PARTE: declarada em data/estado_de_leitura.json",
     "Política y gobierno (politicaygobierno.cide.edu/index.php/pyg/article/download/117/34) "
     "— CIDE, acesso aberto, artigo revisado por pares. SEM DECLARAÇÃO DE LICENÇA LIDA NO "
     "ARQUIVO, como outras 25 peças do corpus. O endereço que o OJS exibe NÃO é o do "
     "arquivo: '/article/view/117/34' devolve HTML e '/article/download/117/34' devolve o "
     "PDF — registrado porque é a rota de obtenção, e rota que não serve o arquivo não é "
     "rota. Obtida em 16/11/2026 pela execução do censo, não por busca"),
    ("RUIBAL_Forms-of-countermovement-and-counter-reform_"
     "Limits-of-Judicialization-CUP_2022_versao-aceita.pdf",
     "RUIBAL, Alba. 'Forms of Countermovement and Counter-Reform in Latin America: Judicial "
     "Backlash or Resources and Political and Legal Opportunities?'. In: BOTERO, Sandra; "
     "BRINKS, Daniel; GONZÁLEZ OCANTOS, Ezequiel (eds.). The Limits of Judicialization: "
     "From Progress to Backlash in Latin American Politics. Cambridge: Cambridge University "
     "Press, 2022, p. 89-114. DOI 10.1017/9781009093859.004",
     "NÃO HÁ DESLOCAMENTO A DECLARAR, E ESTA É A QUINTA VARIANTE DE ARMADILHA DE NUMERAÇÃO "
     "DO EIXO 12 — E A PIOR DE TODAS, por uma razão que as quatro anteriores não têm: ESTE "
     "ARQUIVO IMPRIME NÚMERO DE PÁGINA EM TODAS AS 20 FOLHAS, de 1 a 20, e NENHUM DELES É "
     "A PAGINAÇÃO PUBLICADA. Quem citar 'p. 7' estará citando página que EXISTE e está "
     "impressa — a do manuscrito aceito, não a do livro. GOLD e PEÑA (2021) foi declarada "
     "a pior das quatro porque não tem paginação nenhuma; esta é pior ainda, porque tem "
     "uma que PARECE citável. E O DESLOCAMENTO NÃO É DERIVÁVEL, o que está MEDIDO e não "
     "suposto: o intervalo publicado 89-114 tem 26 páginas e o arquivo tem 20 folhas — as "
     "diagramações diferem em 6 páginas, de modo que não existe soma constante que leve "
     "uma à outra. `fonte_pagina` guardaria a FOLHA DO ARQUIVO, e a paginação citável do "
     "capítulo não está reproduzida aqui. A CITAÇÃO COMPLETA, COM O INTERVALO PUBLICADO, "
     "ESTÁ NA FOLHA 1 DO PRÓPRIO ARQUIVO — é o que distingue esta peça de GOLD e PEÑA, "
     "onde o intervalo teve de ser buscado fora",
     "NÃO ANCORA REGISTRO. É a SEGUNDA peça de RUIBAL no eixo, e a que TIPIFICA: identifica "
     "quatro formas de contramobilização e contrarreforma na América Latina (folha 2) e "
     "apresenta a tipologia na Tabela 1 (folha 4), e o TIPO BRASILEIRO É LEGISLATIVO — "
     "'the influence of conservative forces on the legislature and the formation of an "
     "inter-religious caucus at the national Congress' (folha 2), não contramobilização de "
     "rua. É o que FECHA o argumento que RUIBAL (2015) abre: o aparato de contramovimento "
     "foi operado na região no CAMPO JURÍDICO, e a lacuna da literatura não é de conceito "
     "nem de região, é de ARENA. E TRAZ A ÚNICA FRASE DE TODA A OBRA DE RUIBAL QUE ENCOSTA "
     "NO OBJETO DESTE PROJETO, na folha 10: o processo permitiu às forças de direita "
     "'capitalize the social unrest manifested in the cycle of street protests started in "
     "June 2013'. É A TESE DA APROPRIAÇÃO CONSERVADORA DITA DENTRO DE UMA PEÇA DE "
     "CONTRAMOVIMENTO — e é UMA ORAÇÃO DE CONTEXTO, NÃO MEDIÇÃO: o capítulo é sobre aborto "
     "e cortes. MEDIDO no arquivo: countermov 25, 'june 2013' 1, 'contra-movi' 0 (porque "
     "escreve em inglês), abeyance 0, spin-off 0. A SONDA DE 16/11/2026 PROCURAVA 'junho "
     "de 2013' EM PORTUGUÊS E DEVOLVEU UM ZERO FALSO para esta peça — a grafia era "
     "inglesa. Lida em PARTE: declarada em data/estado_de_leitura.json",
     "Cadmus, repositório do Instituto Universitário Europeu "
     "(cadmus.eui.eu/bitstreams/44e120d2-9a52-51d9-bfc3-26f74537cdf1/download) — VERSÃO "
     "ACEITA do autor, em acesso aberto. SEM DECLARAÇÃO DE LICENÇA LIDA NO ARQUIVO. O "
     "endereço que o OpenAlex serve para esta peça é o caminho LEGADO "
     "(cadmus.eui.eu/bitstream/1814/74940/1/...pdf), que responde HTTP 200 COM UM CORPO DE "
     "ERRO 502 DE PROXY DENTRO: o 200 é do proxy e não do arquivo, e quem conferisse só o "
     "código de status registraria sucesso. O endereço acima saiu do registro do próprio "
     "repositório. Obtida em 16/11/2026"),
]:
    PROCEDENCIA["Fontes/12_Camada-T-1_Literatura/" + _arq] = (
        _orig, "literatura", "{} | {} | {}".format(_ref, _desloc, _nota))

# Eixo 13 — a literatura do bolsonarismo como fenômeno de mobilização. DEZOITO
# peças, em três procedências distintas, e a distinção é o que este bloco existe
# para registrar:
#
#   (a) DOZE coletadas em 04/10/2026 pela tarefa 25 via OpenAlex, com DOI resolvido
#       e título conferido contra o que o OpenAlex devolve (os DOIS eixos da regra
#       de 29/09: existir não é estar bem atribuído). **Nenhuma lida, nenhuma
#       ancorando registro.** Isto está escrito aqui, e não só no documento 13,
#       porque é a declaração que impede o acidente: um arquivo em Fontes/ parece
#       lastro, e estas doze são fila de leitura.
#
#   (b) DUAS lidas na fonte na terceira rodada do mesmo dia, por encaminhamento do
#       pesquisador, e que ANCORAM registro com página — Araujo e Sales (2022) e
#       Fernandes e Silva (2021). Entram no mesmo padrão do eixo 12: offset de
#       paginação declarado e transcrição conferida por conferir_paginas.py.
#
#   (c) QUATRO entregues pelo pesquisador em 04/10/2026, as mesmas que a coleta
#       automatizada não alcançara (Cambridge, SAGE, Oxford e um OJS equatoriano).
#       **Coletadas, não lidas.** O bloqueio era do acesso automatizado, não da
#       obra: é o resultado que o documento 13 registra, e a entrega o confirma.
#       Duas trazem correção de atribuição — ver o campo de nota de cada uma.
_COLETA25 = ("Coleta da tarefa 25 (04/10/2026) via OpenAlex — acesso aberto, "
             "artigo revisado por pares. COLETADA, NÃO LIDA: não ancora registro")
for _arq, _ref, _serve in [
    ("MESSENBERG_A-direita-que-saiu-do-armario_Sociedade-e-Estado-32-3_2017.pdf",
     "MESSENBERG, Débora. 'A direita que saiu do armário: a cosmovisão dos formadores de "
     "opinião dos manifestantes de direita'. Sociedade e Estado, v. 32, n. 3, 2017. "
     "DOI 10.1590/s0102-69922017.3203004",
     "PT-02 — cosmovisão dos manifestantes de direita de 2015-2016"),
    ("ROCHA_Imposto-e-roubo-contrapublico-ultraliberal_Dados-62-3_2019.pdf",
     "ROCHA, Camila. \"'Imposto é Roubo!' A Formação de um Contrapúblico Ultraliberal e os "
     "Protestos Pró-Impeachment de Dilma Rousseff\". Dados, v. 62, n. 3, 2019. "
     "DOI 10.1590/001152582019189",
     "PT-02 e PT-03 — formação do contrapúblico ultraliberal e os protestos pró-impeachment"),
    ("CESARINO_Identidade-e-representacao-no-bolsonarismo_Revista-de-Antropologia-62-3_2019.pdf",
     "CESARINO, Letícia. 'Identidade e representação no bolsonarismo'. Revista de "
     "Antropologia, v. 62, n. 3, 2019. DOI 10.11606/2179-0892.ra.2019.165232",
     "PT-04 — a obra que PT-04 citava sem ter; entra no corpus pela primeira vez"),
    ("CESARINO_Bolsonarismo-sem-Bolsonaro-publicos-antiestruturais_Revista-do-IEB-82_2022.pdf",
     "CESARINO, Letícia. 'Bolsonarismo sem Bolsonaro? Públicos antiestruturais na nova "
     "fronteira cibernética'. Revista do Instituto de Estudos Brasileiros, n. 82, 2022. "
     "DOI 10.11606/issn.2316-901x.v1i82p162-188",
     "PT-06 — públicos antiestruturais e o ecossistema informacional, que é a junta da cadeia"),
    ("TATAGIBA_Entre-as-ruas-e-as-instituicoes-impeachment_Lusotopie-17-1_2018.pdf",
     "TATAGIBA, Luciana. 'Entre as ruas e as instituições: os protestos e o impeachment de "
     "Dilma Rousseff'. Lusotopie, v. 17, n. 1, p. 112-135, 2018. DOI 10.1163/17683084-12341714",
     "PT-02 e PT-03 — mesmo número da Lusotopie em que está Kunrath Silva (2018)"),
    ("SANTOS-TANSCHEIT_Quando-velhos-atores-saem-de-cena-nova-direita_Colombia-Internacional-99_2019.pdf",
     "SANTOS, Fabiano; TANSCHEIT, Talita. 'Quando velhos atores saem de cena: a ascensão da "
     "nova direita política no Brasil'. Colombia Internacional, n. 99, 2019. "
     "DOI 10.7440/colombiaint99.2019.06",
     "PT-04 — ascensão da nova direita política"),
    ("CARVALHO-TATAGIBA_Quando-o-conflito-eleitoral-extravasa-para-as-ruas_Lua-Nova-124_2025.pdf",
     "CARVALHO, Priscila Delgado de; TATAGIBA, Luciana. 'Quando o conflito eleitoral "
     "extravasa para as ruas: protestos e eleições presidenciais no Brasil'. Lua Nova, "
     "n. 124, 2025. DOI 10.1590/0102-124046pd/124",
     "PT-04 e T-1 operacional — conflito eleitoral que extravasa para as ruas"),
    ("KAYSEL-BIANCHI_Bolsonarismo-como-coalizao-discursiva-de-extrema-direita_Caderno-CRH-38_2025.pdf",
     "KAYSEL, André; BIANCHI, Álvaro. 'Bolsonarismo como coalizão discursiva de "
     "extrema-direita'. Caderno CRH, v. 38, 2025. DOI 10.9771/ccrh.v38i0.66145",
     "PT-04 — o bolsonarismo como coalizão, não como partido nem como movimento único"),
    ("NUNES_A-palavra-e-a-coisa-bolsonarismo-como-infraestrutura_Lua-Nova-122_2024.pdf",
     "NUNES, Rodrigo. 'A palavra e a coisa: bolsonarismo como convergência, horizonte, "
     "infraestrutura, ecologia'. Lua Nova, n. 122, 2024. DOI 10.1590/0102-001020rn/122",
     "PT-06 — bolsonarismo como infraestrutura e ecologia, vocabulário próximo do mecanismo "
     "que PT-06 afirma"),
    ("MENDONCA-FREITAS_Fake-news-e-o-repertorio-contemporaneo-de-acao-politica_Dados-66-2_2022.pdf",
     "MENDONÇA, Ricardo Fabrino; FREITAS, Viviane Gonçalves. 'Fake News e o Repertório "
     "Contemporâneo de Ação Política'. Dados, v. 66, n. 2, 2022. "
     "DOI 10.1590/dados.2023.66.2.301",
     "PT-06 — desinformação tratada como repertório, que é o vocabulário do codebook"),
    ("MENDONCA-DOMINGUES_Protestos-contemporaneos-e-a-crise-da-democracia_RBCP-37_2021.pdf",
     "MENDONÇA, Ricardo Fabrino; DOMINGUES, Letícia Birchal. 'Protestos contemporâneos e a "
     "crise da democracia'. Revista Brasileira de Ciência Política, n. 37, 2021. "
     "DOI 10.1590/0103-3352.2022.37.246424",
     "PT-05 — protesto e erosão democrática"),
    ("CHAGAS-CARREIRO_Far-right-digital-activism-in-polarized-contexts_Media-and-Communication-10-4_2022.pdf",
     "CHAGAS, Viktor; CARREIRO, Rodrigo. 'Far-Right Digital Activism in Polarized Contexts'. "
     "Media and Communication, v. 10, n. 4, 2022. DOI 10.17645/mac.v10i4.5622",
     "PT-06 — ativismo digital de extrema-direita"),
]:
    PROCEDENCIA["Fontes/13_Bolsonarismo-mobilizacao/" + _arq] = (
        _COLETA25, "literatura", "{} | SERVE A: {}".format(_ref, _serve))

# (b) As duas LIDAS na terceira rodada de 04/10/2026, por encaminhamento do
# pesquisador. Ancoram registro com página, e por isso declaram offset — a regra
# do eixo 12 vale igual aqui.
_LIDAS25 = ("Coleta da tarefa 25 (04/10/2026) via OpenAlex, LIDA NA FONTE na "
            "terceira rodada do mesmo dia — acesso aberto, artigo revisado por "
            "pares. ANCORA REGISTRO com página")
for _arq, _ref, _desloc, _serve in [
    ("ARAUJO-SALES_Atuacao-politica-das-Forcas-Armadas-e-bolsonarismo_Cadernos-do-Tempo-Presente-13-1_2022.pdf",
     "ARAUJO, Rafael; SALES, Jean Rodrigues. 'Atuação política das Forças Armadas e o "
     "fenômeno bolsonarista no Brasil (2013-2022)'. Cadernos do Tempo Presente, v. 13, n. 1, "
     "p. 26-42, 2022. DOI 10.33662/ctp.v13i01.17763",
     "PÁGINA IMPRESSA = PDF + 25, e o offset é DERIVADO, não lido: as páginas deste PDF não "
     "imprimem número algum. O que se lê, no cabeçalho corrente de toda página, é o "
     "intervalo do artigo — 'p. 26-42' — e o PDF tem exatamente 17 páginas, 42-26+1. A "
     "derivação é aritmética e verificável; não é leitura de rótulo",
     "PT-02, PT-04, PT-05 e PT-12 — a genealogia do apelo de intervenção militar depois de "
     "junho de 2013 (PDF p. 4), a assertividade da caserna (p. 5), a instrumentalização "
     "autoritária das manifestações (p. 6), motociatas, artigo 142 e 'kit Covid' (p. 8) e a "
     "superação parcial da atomização das direitas depois de 2013 (p. 11)"),
    ("FERNANDES-SILVA_Dinamicas-do-controle-a-acao-coletiva-policiamento_Mediacoes-26-3_2021.pdf",
     "FERNANDES, Eduardo Georjão; SILVA, Camila Farias da. 'Dinâmicas do controle à ação "
     "coletiva: o policiamento a protestos no Rio Grande do Sul'. Mediações, v. 26, n. 3, "
     "p. 485-502, 2021. DOI 10.5433/2176-6665.2021v26n3p485",
     "PÁGINA IMPRESSA = PDF + 484, e este offset É LIDO: a p. 1 do PDF imprime '485'",
     "PT-02 — e resolve o conflito, em vez de declará-lo. O que PT-02 chamava de 'tolerância "
     "policial' não se sustenta: as autoras documentam 'o uso prevalente de táticas de "
     "repressão física, pouco tolerantes' (PDF p. 8) e seletividade pelo grau de contestação "
     "à ordem (p. 10). DOIS LIMITES DECLARADOS: um só estado (RS) e série que termina em "
     "2015, de modo que a peça não cobre 2015-2016 inteiro nem 2018-2022"),
]:
    PROCEDENCIA["Fontes/13_Bolsonarismo-mobilizacao/" + _arq] = (
        _LIDAS25, "literatura", "{} | {} | SERVE A: {}".format(_ref, _desloc, _serve))

# (c) As QUATRO que a coleta automatizada não alcançou, entregues pelo pesquisador
# em 04/10/2026 depois que o encaminhamento 4 pediu os links. A entrega confirma o
# achado de acesso do documento 13: o bloqueio era do acesso automatizado, não da
# obra. COLETADAS, NÃO LIDAS — valem exatamente como as doze do bloco (a).
#
# E duas trazem CORREÇÃO DE ATRIBUIÇÃO, apurada ao abrir o arquivo. A lista que o
# projeto vinha carregando dizia 'Gohn 2020' e 'Farias e Casarões 2022'. Nenhuma
# das duas estava certa, e o padrão é o de sempre nesta pesquisa: o identificador
# certo no referente errado.
_ENTREGA25 = ("Entregue pelo pesquisador em 04/10/2026 (encaminhamento 4 da "
              "terceira rodada) — peça que a coleta automatizada da tarefa 25 não "
              "alcançou. COLETADA, NÃO LIDA: não ancora registro")
for _arq, _ref, _desloc, _serve in [
    ("GOHN_Ciclos-de-protestos-no-Brasil-1970-2019_Mundos-Plurales-6-1_2019.pdf",
     "GOHN, Maria da Glória. 'Ciclos de protestos no Brasil: 1970-2019'. mundosplurales — "
     "Revista Latinoamericana de Políticas y Acción Pública, FLACSO Sede Ecuador, v. 6, "
     "n. 1, p. 93-119, 2019. DOI 10.17141/mundosplurales.1.2019.3925",
     "PÁGINA IMPRESSA = PDF + 92, offset LIDO: a p. 1 do PDF imprime '93'. CORREÇÃO DE ANO: "
     "o projeto vinha listando esta peça como 'Gohn 2020'. É de 2019 — o próprio DOI traz "
     "'.1.2019.' e o rodapé registra 'Recibido: 3/4/2019 - Aceptado: 17/11/2019'",
     "PT-01 a PT-04, e também a tarefa 10 — é levantamento de cinco décadas de estudos "
     "brasileiros de protesto, com o quinto ciclo definido como 'pós junho de 2013'. É a "
     "única peça do corpus que faz o balanço da própria literatura brasileira. "
     "**LIDA EM PARTE em 08/10/2026** — introdução, primeiro ciclo, quinto ciclo e "
     "conclusões (PDF p. 1-4, 17-18) — para resolver a pendência da tarefa 10 que o "
     "pesquisador delegou. NÃO ANCORA REGISTRO: a leitura serviu para decidir o escopo "
     "da tarefa, não para pôr página em campo de codebook. E traz uma cifra que o "
     "projeto NÃO deve usar sem outra fonte: “após junho de 2013 mais de trinta grupos "
     "foram criados” (impressa 109), que a autora credita a si mesma (Gohn 2017a)"),
    ("VON-BULOW-ABERS_Denialism-and-populism-two-sides-of-a-coin_Government-and-Opposition-59_2024.pdf",
     "VON BÜLOW, Marisa; ABERS, Rebecca Neaera. 'Denialism and Populism: Two Sides of a Coin "
     "in Jair Bolsonaro’s Brazil'. Government and Opposition, v. 59, p. 998-1016, 2024. "
     "DOI 10.1017/gov.2022.14",
     "PÁGINA IMPRESSA = PDF + 997 (p. 998-1016 em 19 páginas de PDF). CORREÇÃO DE ANO, e é "
     "uma armadilha de citação: o slug do DOI é 'gov.2022.14' e a primeira publicação "
     "on-line é de 10/05/2022, mas o FASCÍCULO é de 2024, v. 59. O projeto vinha listando "
     "'von Bülow e Abers 2022'. O ano do DOI não é o ano de publicação",
     "PT-05 e PT-06 — é a peça que sustenta, com pesquisa, o que PT-06 afirma sem âncora: "
     "as autoras argumentam que o bolsonarismo precisa ser entendido como MOVIMENTO SOCIAL, "
     "não só como ideologia, e analisam o negacionismo pandêmico de março/2020 a "
     "outubro/2021 — exatamente o período de PT-06"),
    ("BASTOS-RECUERO_The-insurrectionist-playbook_Social-Media-and-Society-out-dez_2023.pdf",
     "BASTOS, Marco; RECUERO, Raquel. 'The Insurrectionist Playbook: Jair Bolsonaro and the "
     "National Congress of Brazil'. Social Media + Society, out.-dez. 2023, p. 1-16. "
     "DOI 10.1177/20563051231211881",
     "SEM OFFSET: a paginação impressa do artigo é 1-16 e o PDF tem 16 páginas. O fascículo "
     "não traz volume nem número impressos na peça — só 'October-December 2023' —, e por "
     "isso o nome do arquivo não os inventa",
     "PT-06 e T-1 operacional — trata o repertório insurrecional do 8 de janeiro nas redes, "
     "e é a peça mais próxima do objeto central desta pesquisa entre as dezoito"),
    ("FARIAS-CASAROES-MAGALHAES_Radical-right-populism-and-the-politics-of-cruelty_Global-Studies-Quarterly-2_2022.pdf",
     "FARIAS, Deborah Barros Leal; CASARÕES, Guilherme; MAGALHÃES, David. 'Radical Right "
     "Populism and the Politics of Cruelty: The Case of COVID-19 in Brazil Under President "
     "Bolsonaro'. Global Studies Quarterly, v. 2, p. 1-13, 2022. DOI 10.1093/isagsq/ksab048",
     "SEM OFFSET: 'Global Studies Quarterly (2022) 2, 1-13' e 13 páginas de PDF. CORREÇÃO DE "
     "AUTORIA: o projeto vinha listando 'Farias e Casarões'. São TRÊS autores — David "
     "Magalhães (PUC-SP e FAAP) faltava. ARMADILHA DE BUSCA JÁ CONHECIDA: o texto usa "
     "ligadura ﬁ ('deﬁned'), de modo que buscar 'defined' sem normalizar NFKC não acha",
     "PT-05 e PT-06 — crueldade como estratégia política sob populismo de direita radical, "
     "no caso da COVID-19. Toca o enquadramento de PT-06, não o ecossistema informacional"),
]:
    PROCEDENCIA["Fontes/13_Bolsonarismo-mobilizacao/" + _arq] = (
        _ENTREGA25, "literatura", "{} | {} | SERVE A: {}".format(_ref, _desloc, _serve))

# ============================================================================
# EIXO 13 LIDO — 09-10/10/2026, por ordem do pesquisador ("Leia as 15 peças não
# lidas do eixo 13"). As atribuições abaixo SOBRESCREVEM as fichas de 04/10 que
# diziam COLETADA, NÃO LIDA, porque deixaram de ser verdade.
#
# O SALDO, e ele é modesto de propósito: das quinze, **cinco produziram conteúdo
# para o codebook** e dez não. Ler e não lançar âncora é resultado legítimo, e
# dizer isso peça por peça é o que impede que "está no corpus" seja confundido
# com "sustenta o registro".
#
# OFFSET DE CADA UMA, medido antes de qualquer citação — e **quatro padrões
# distintos num só eixo**: fólio de fascículo (Cesarino 2019 +529, Messenberg
# +620, Santos e Tanscheit +149, Chagas et al. +41, Cesarino 2022 +161);
# numeração interna do artigo, que PARECE fólio (Bastos e Recuero, Farias et al.,
# Kaysel e Bianchi, Mendonça e Domingues); localizador eletrônico sem paginação
# impressa (Carvalho e Tatagiba, Nunes, Rocha, Mendonça et al.); e PDF gerado
# pela OpenEdition, cuja numeração própria não é a do fascículo (Tatagiba 2018).
#
# QUATRO CORREÇÕES DE ATRIBUIÇÃO que só apareceram ao abrir os arquivos, e em
# três delas o rótulo errado estava no nome que NÓS demos ao arquivo:
#  1. CHAGAS E CARREIRO são **quatro** autores: Viktor Chagas, Rodrigo Carreiro,
#     Nina Santos e Guilherme Popolin.
#  2. MENDONÇA E FREITAS são **quatro** autores — Ricardo Fabrino Mendonça,
#     Viviane Gonçalves Freitas, Camilo de Oliveira Aggio e Nina Fernandes dos
#     Santos — e o ano é **2023**, não 2022: o cabeçalho corrente traz "DADOS,
#     vol.66 (2): e20200213, 2023".
#  3. MENDONÇA E DOMINGUES é de **2022**, não 2021: o cabeçalho traz "Nº 37-2022"
#     e o DOI é 10.1590/0103-3352.2022.37.246424.
#  4. TATAGIBA (2018) tem paginação impressa **112-135** em Lusotopie XVII(1), o
#     que a folha de rosto declara — e o PDF tem 20 páginas com numeração própria.
#
# UMA FALHA DE EXTRAÇÃO QUE NÃO É AUSÊNCIA DE TEXTO, e é a mais perigosa do eixo:
# o PDF de TATAGIBA (2018) tem camada de texto **CIFRADA**. As letras saem
# deslocadas, e em DUAS DIREÇÕES OPOSTAS no mesmo arquivo: o corpo do texto sai
# em -3 ("(QWUHDVUXDV" = "ENTRE AS RUAS") e a folha de rosto em +3
# ("Irplqlmfb" = "Lusotopie"), porque são duas fontes embutidas com mapas
# CID->Unicode quebrados em sentidos contrários. Consequência prática: **toda
# busca de termo devolve zero**, e quem não decifrar conclui "sem camada de
# texto". Os acentuados seguem um terceiro mapa (© -> Ç, · -> Õ). **A PEÇA NÃO
# PODE ANCORAR TRANSCRIÇÃO:** decodificar por heurística produziria uma
# transcrição que não existe no original. Precisa de cópia limpa ou de OCR.
_LIDO13 = ("Coleta da tarefa 25 (04/10/2026) via OpenAlex. **LIDA EM 09-10/10/2026**, "
           "por ordem do pesquisador. O que a leitura produziu está dito abaixo, "
           "peça por peça")
for _arq, _desloc, _leitura in [
    # ---- as cinco que produziram conteudo para o codebook --------------------
    ("CESARINO_Bolsonarismo-sem-Bolsonaro-publicos-antiestruturais_Revista-do-IEB-82_2022.pdf",
     "PÁGINA IMPRESSA = PDF + 161 (PDF p. 1 = impressa 162), MEDIDO; o artigo declara "
     "p. 162-188",
     "**ANCORA PT-06, e fecha duas pendências de uma vez.** (a) O registro declarava "
     "desde agosto que citava esta peça SEM TÊ-LA LIDO; a declaração caiu. (b) A peça "
     "corrobora o mecanismo retificado em 04/10, de literatura independente: o "
     "bolsonarismo se define menos por conteúdo que por mobilização performativa "
     "contínua orientada por métricas em tempo real (p. 164 impressa). (c) E tira "
     "Telegram e WhatsApp da condição de nomes sem verificação, com a distinção "
     "FUNCIONAL entre plataforma aberta de massa e aplicativo de mensagem fechado "
     "(p. 181 impressa). ARMADILHA DECLARADA: a peça tem SETE ocorrências de “limiar” "
     "e NENHUMA serve a PT-29 — é limiar transformacional, da antiestrutura de Turner, "
     "não o modelo de limiar de Granovetter"),
    ("NUNES_A-palavra-e-a-coisa-bolsonarismo-como-infraestrutura_Lua-Nova-122_2024.pdf",
     "SEM PAGINAÇÃO IMPRESSA DE FASCÍCULO: Lua Nova usa localizador eletrônico "
     "(e122020rn) e o artigo numera 1 a 20. Impressa = PDF",
     "**ANCORA PT-12A**, e é a primeira corroboração de literatura que aquele registro "
     "tem: a arquitetura de duas camadas era achado sobre os dados do COAF, sem "
     "literatura que a nomeasse. Nunes descreve as ecologias da extrema direita como "
     "edifício de várias camadas em que cada camada descendente preside sobre um "
     "público menor (p. 11), compara a estrutura à do marketing multinível, e liga "
     "explicitamente essa estrutura ao 8 de janeiro (p. 13). **E oferece um mecanismo "
     "RIVAL ao de PT-29**: os agitadores obrigados a dar válvula de escape à pressão "
     "acumulada sob pena de perder prestígio (p. 14) — que é obrigação reputacional, "
     "não transposição de limiar. LIMITE: não analisa o financiamento nem cita o COAF"),
    ("CARVALHO-TATAGIBA_Quando-o-conflito-eleitoral-extravasa-para-as-ruas_Lua-Nova-124_2025.pdf",
     "SEM PAGINAÇÃO IMPRESSA DE FASCÍCULO: localizador eletrônico (e124046pd), "
     "numeração própria 1 a 46. Impressa = PDF",
     "**ANCORA PT-62**, e QUALIFICA o nome do mecanismo: o acampamento de Brasília foi "
     "a base da manifestação que terminou na invasão, e depois os acampamentos "
     "perderam volume até serem desmobilizados em operações do exército (p. 35) — com "
     "a palavra desmobilizados entre aspas, que é ressalva das autoras. Deslocamento "
     "endógeno e desmobilização por operação estatal não são o mesmo mecanismo. É "
     "também a peça mais próxima do argumento geral do projeto: protestos não apenas "
     "sinalizam eleições contestadas, eles ajudam a produzi-las (resumo, p. 45)"),
    ("BASTOS-RECUERO_The-insurrectionist-playbook_Social-Media-and-Society-out-dez_2023.pdf",
     "NUMERAÇÃO INTERNA DO ARTIGO, 1 a 16, que parece fólio e não é: a SAGE pagina "
     "por artigo. Impressa = PDF",
     "**NÃO ANCORA, e o motivo é o achado.** A peça parecia corroborar a referência ao "
     "Sri Lanka de PT-19 com literatura revisada por pares, e NÃO corrobora: a frase "
     "“ostensibly inspired by the coups in Sri Lanka and Thailand” (p. 4) está no "
     "parágrafo de revisão e é atribuída a Keulenaar et al. (2023), que a própria peça "
     "qualifica como relatório NÃO PUBLICADO. A mesma cadeia desqualifica a divisão de "
     "plataformas que a mesma página afirma. **Citar isso seria citar uma citação.** O "
     "limite está escrito em PT-19. O que é dos autores — os enquadramentos do "
     "playbook a partir das declarações de Bolsonaro e a penetração entre "
     "parlamentares — não foi usado por nenhum registro ainda"),
    ("MADEIRA-MARONA-DEL-RIO_Democracia-e-justica-na-America-Latina_EdUERJ_2022.pdf",
     "PÁGINA IMPRESSA = PDF − 2 (ver o bloco do eixo 14)",
     "**ANCORA PT-03C** — não é peça do eixo 13, está aqui só como remissão. Ver o "
     "bloco do eixo 14 e a nota de PT-03C: é a primeira literatura a interpretar o "
     "arco judicial, que até 09/10 se apoiava só em acórdãos"),
    # ---- as dez que foram lidas e nao produziram ancora ----------------------
    ("CESARINO_Identidade-e-representacao-no-bolsonarismo_Revista-de-Antropologia-62-3_2019.pdf",
     "PÁGINA IMPRESSA = PDF + 529 (PDF p. 1 = impressa 530), MEDIDO; p. 530-557",
     "LIDA, NÃO ANCORA. É a obra que PT-04 citava sem ter, e a leitura mostra por que "
     "não fecha o registro: o argumento é sobre identidade e representação — corpo "
     "digital do rei, bivalência conservadorismo-neoliberalismo, pessoa fractal —, não "
     "sobre a passagem do ciclo de protestos ao bolsonarismo, que é o que PT-04 "
     "afirma. TEM MATERIAL PERTINENTE A OUTRO REGISTRO: 20 ocorrências de WhatsApp, e "
     "a tese de que a eficácia da circulação veio da replicação espontânea por "
     "usuários comuns, via contágio, no plano do deutero-aprendizado de Bateson e sem "
     "ser necessariamente consciente para os atores. Isso toca PT-29, e é decisão do "
     "pesquisador se entra"),
    ("MESSENBERG_A-direita-que-saiu-do-armario_Sociedade-e-Estado-32-3_2017.pdf",
     "PÁGINA IMPRESSA = PDF + 620 (PDF p. 1 = impressa 621), MEDIDO; p. 621-647",
     "LIDA, NÃO ANCORA. Cosmovisão dos formadores de opinião dos manifestantes de "
     "2015, por grupos focais e postagens — serve à caracterização do campo em PT-02, "
     "que já está ancorada em Alonso (2023) e Kunrath Silva (2023)"),
    ("ROCHA_Imposto-e-roubo-contrapublico-ultraliberal_Dados-62-3_2019.pdf",
     "SEM PAGINAÇÃO IMPRESSA: Dados usa localizador eletrônico (e20190076) e o rodapé "
     "traz contagem interna (3-42). Impressa = PDF",
     "LIDA, NÃO ANCORA. Formação do contrapúblico ultraliberal em fóruns e comunidades "
     "virtuais desde mais de dez anos antes de 2019 — converge com a datação do ator "
     "que PT-02 já declara em nota, sem acrescentar página nova a campo nenhum"),
    ("SANTOS-TANSCHEIT_Quando-velhos-atores-saem-de-cena-nova-direita_Colombia-Internacional-99_2019.pdf",
     "PÁGINA IMPRESSA = PDF + 149 (PDF p. 2 = impressa 151), MEDIDO; declara p. 151-186",
     "LIDA, NÃO ANCORA. Ascensão da nova direita política pela via partidária e "
     "eleitoral; o codebook codifica mobilização de rua"),
    ("MENDONCA-DOMINGUES_Protestos-contemporaneos-e-a-crise-da-democracia_RBCP-37_2021.pdf",
     "NUMERAÇÃO INTERNA DO ARTIGO, 1 a 36. Impressa = PDF. **ANO CORRIGIDO: 2022**, "
     "não 2021 — o cabeçalho traz Nº 37-2022 e o DOI 10.1590/0103-3352.2022.37.246424",
     "LIDA, NÃO ANCORA. Relação entre protestos massivos e crise da democracia em "
     "chave comparada; é moldura teórica, não evidência sobre o caso"),
    ("MENDONCA-FREITAS_Fake-news-e-o-repertorio-contemporaneo-de-acao-politica_Dados-66-2_2022.pdf",
     "SEM PAGINAÇÃO IMPRESSA: localizador eletrônico (e20200213). Impressa = PDF. "
     "**ANO CORRIGIDO: 2023**, e são **QUATRO** autores — Mendonça, Freitas, Aggio e "
     "Nina Fernandes dos Santos",
     "LIDA, NÃO ANCORA. Lê as fake news pelas lentes do repertório do confronto "
     "político, que é vocabulário do projeto, mas o objeto é a noção de fake news e "
     "seus antídotos, não um elo da cadeia de 8 de janeiro"),
    ("CHAGAS-CARREIRO_Far-right-digital-activism-in-polarized-contexts_Media-and-Communication-10-4_2022.pdf",
     "PÁGINA IMPRESSA = PDF + 41 (PDF p. 2 = impressa 43), MEDIDO; p. 42-55. "
     "**SÃO QUATRO AUTORES:** Chagas, Carreiro, Nina Santos e Guilherme Popolin",
     "LIDA, NÃO ANCORA — e CONTRARIA a expectativa que a ficha de 04/10 criara. Era "
     "candidata a dar âncora de primeira mão ao Telegram e ao WhatsApp de PT-06, e o "
     "objeto é outro: guerras de hashtag no Twitter, com zero ocorrências de Telegram "
     "e três de WhatsApp. Quem fechou a pendência foi Cesarino (2022)"),
    ("KAYSEL-BIANCHI_Bolsonarismo-como-coalizao-discursiva-de-extrema-direita_Caderno-CRH-38_2025.pdf",
     "NUMERAÇÃO INTERNA DO ARTIGO, 1 a 14. Impressa = PDF",
     "LIDA, NÃO ANCORA REGISTRO, mas é a peça mais pertinente à TAREFA 19: recusa "
     "“populismo” como caracterização do bolsonarismo por ser ampla e normativa, e "
     "propõe extrema direita como conceito **espacial e relacional**. É argumento "
     "sobre nome de conceito, que é exatamente o que a tarefa 19 decide"),
    ("FARIAS-CASAROES-MAGALHAES_Radical-right-populism-and-the-politics-of-cruelty_Global-Studies-Quarterly-2_2022.pdf",
     "NUMERAÇÃO INTERNA DO ARTIGO, 1 a 13 (art. ksab048). Impressa = PDF",
     "LIDA, NÃO ANCORA. Modelo de duas dimensões da crueldade sob populismo de direita "
     "radical, aplicado à Covid-19 — três tipos ideais: minimizar, culpar, conspirar. "
     "Serve a PT-06 como caracterização do governo, não como elo causal"),
    ("TATAGIBA_Entre-as-ruas-e-as-instituicoes-impeachment_Lusotopie-17-1_2018.pdf",
     "PAGINAÇÃO IMPRESSA 112-135, declarada na folha de rosto; o PDF é gerado pela "
     "OpenEdition e tem 20 páginas com numeração própria, de modo que **não há "
     "correspondência utilizável entre PDF e fascículo**",
     "LIDA, E **PODE ANCORAR TRANSCRIÇÃO** — CORRIGIDO EM 10/10/2026. Em 09/10 eu "
     "declarei o oposto, e a declaração estava errada: eu havia lido o arquivo com "
     "**pypdf**, que o devolve embaralhado, e não pelo `texto_pagina()` do próprio "
     "conferidor, que concatena TRÊS leituras — pypdf, PyMuPDF cru e PyMuPDF com "
     "conserto de glifo por span — e basta uma servir. A fonte quebrada é "
     "`Gentium-Book-Basic`, que já estava em `FONTES_DESLOCADAS` desde 04/10 por "
     "causa de Kunrath Silva (2018), do mesmo editor. Eu diagnostiquei como "
     "armadilha nova o que o projeto havia resolvido cinco dias antes. Conferido: "
     "duas de três frases colhidas na versão limpa da OpenEdition foram localizadas "
     "no PDF pelo conferidor. O argumento — o nexo entre política "
     "contestatória e institucional na abordagem do confronto político, e o êxito dos "
     "protestos pelo impeachment atribuído à conformação laboriosa de uma base social "
     "antipetista — é pertinente a PT-02 e PT-03, que já estão ancorados em peças "
     "legíveis. **Pedir cópia limpa ou OCR é item de decisão**"),
]:
    PROCEDENCIA["Fontes/13_Bolsonarismo-mobilizacao/" + _arq] = (
        _LIDO13, "literatura", "{} | {}".format(_desloc, _leitura))

# Eixo 14 — literatura brasileira em LIVRO, coletada em 08/10/2026 pela tarefa 10.
# A tarefa existe porque as sínteses do eixo bibliográfico têm ZERO referências
# sobre o Brasil, e porque o que falta não tem DOI de artigo: tem ISBN.
#
# **NENHUMA DAS SETE FOI LIDA, E NENHUMA ANCORA REGISTRO.** Fila de leitura, como
# as doze não lidas do eixo 13. Quem for ancorar precisa abrir, ler e pôr página.
#
# O QUE A COLETA MOSTROU, e é resultado antes de qualquer leitura: **o cânone
# brasileiro de movimentos sociais NÃO está em acesso aberto como livro.** Busca
# nominal no OpenAlex por dezenove autores, exigindo autoria casada, devolveu
# ZERO para Gohn, Sader, Scherer-Warren, Avritzer, Doimo, Telles, Abranches,
# Nobre, Solano e Messenberg. Esses são livros de editora comercial (Paz e Terra,
# Vozes, Companhia das Letras, Todavia) e seguem dependendo dos arquivos do
# pesquisador, como Alonso (2023) dependeu.
#
# ARMADILHA DE NUMERAÇÃO, QUINTA VARIANTE — **RETIRADA DO CORPUS EM 08/10/2026,
# À NOITE, e esta é a primeira vez que uma armadilha de numeração sai em vez de
# ser declarada.** Os oito offprints de *Giros à direita* traziam cada um as
# MESMAS 12 páginas de pré-textuais do volume e só então o capítulo, sempre na
# PDF p. 13: o deslocamento era diferente em cada arquivo (+0, +7, +33, +58, +77,
# +109, +161, +209) e **a mesma página de PDF significava páginas impressas
# diferentes em arquivos distintos do mesmo volume**. O pesquisador mandou
# resolver a pendência e entregou o volume inteiro; a coleta pela API REST do
# IBICT (deposita/166) baixou o mesmo arquivo, e **o SHA-256 das duas cópias é
# idêntico** — 560f5bd947c323249d4018988d151ad292c830a6473bce96f4218ab5104c9f67 —,
# de modo que a procedência é dupla e concordante.
#
# **O VOLUME TEM OFFSET ZERO: impressa = PDF, de p. 9 a p. 256**, porque as oito
# páginas de pré-textuais não são numeradas e a numeração impressa começa em 9 na
# PDF p. 9. Um arquivo, um offset, e o offset é a identidade. Os oito offprints
# foram removidos do corpus.
#
# **E A TROCA NÃO FOI SÓ HIGIENE: entraram três capítulos que o corpus não
# tinha** — Torres (p. 159-173, política educacional do governo Bolsonaro), Costa
# Filho (p. 193-221, Gustavo Barroso e o antissemitismo nos anos 1930) e Marques
# (p. 241-255, *O conto da aia* como distopia líbero-conservadora). O volume tem
# ONZE capítulos e o corpus tinha oito. Nenhum registro apontava para os
# offprints (zero ocorrências de SertaoCult no JSON), de modo que a troca não
# tocou âncora nenhuma.
#
# OFFSET DOS QUATRO LIVROS, MEDIDO EM 08/10/2026 À NOITE, e a lição é dura: **a
# diferença entre o total impresso declarado na ficha e o total de páginas do PDF
# NÃO é o offset.** Lavalle et al. declara 411 impressas em 414 de PDF (diferença
# 3) e o offset é 2; Abers declara 356 em 359 (diferença 3) e o offset é 2;
# Madeira et al. declara 423 em 427 (diferença 4) e o offset é 2. Derivar o
# deslocamento da aritmética da ficha — que é o que o caso Araujo e Sales ensinou
# a fazer a partir de um intervalo declarado — daria a resposta ERRADA nos três.
# Só a folha impressa na página decide. Singer et al., do mesmo dia e de outra
# editora, tem offset 1. **Quatro livros, três editoras, três offsets, e o volume
# com zero: não há atalho que sobreviva.**
#
# UM CANAL DE CONFERÊNCIA QUE APARECEU DE GRAÇA: Abers e Madeira saíram do
# InDesign com o rodapé de diagramação embutido no PDF (“v3 - Miolo - Ativismo
# institucional.indd 18”), e esse número é a folha impressa. Serve para medir o
# offset mesmo nas páginas de pré-textual, onde a folha não é impressa.
#
# UMA FALHA DE EXTRAÇÃO DECLARADA, no arquivo de Abers: em 4 das 359 páginas o
# pypdf devolve nomes de glifo (/uni0041/uni0074...) em vez de caracteres, porque
# a fonte de display é CFF Type1 sem o fontTools instalado. São 62 ocorrências em
# 772.578 caracteres, todas em títulos. **Quem buscar termo nessas quatro páginas
# recebe zero por defeito do extrator, não por ausência no texto** — é irmã da
# armadilha da ligadura ﬁ, e por isso fica escrita aqui.
_COLETA10 = ("Coleta da tarefa 10 (08/10/2026) — literatura brasileira em livro, "
             "acesso aberto, verificada nos dois eixos (o arquivo é PDF e o "
             "título/autoria lidos DENTRO dele casam). COLETADA, NÃO LIDA: não "
             "ancora registro")
for _arq, _ref, _desloc, _serve in [
    ("SINGER-ARAUJO-RUGITSKY_O-Brasil-no-inferno-global_FFLCH-USP_2022.pdf",
     "SINGER, André; ARAUJO, Cicero; RUGITSKY, Fernando (orgs.). O Brasil no inferno "
     "global: capitalismo e democracia fora dos trilhos. São Paulo: FFLCH/USP, 2022. "
     "ISBN 978-85-7506-408-5. DOI 10.11606/9788575064085",
     "PÁGINA IMPRESSA = PDF − 1, MEDIDO EM 08/10/2026 (PDF p. 9 = impressa 8). O "
     "registro anterior dizia SEM OFFSET DECLARADO e mandava não assumir PDF = "
     "impressa; estava certo em mandar, e o valor agora está medido",
     "PT-01 a PT-05 — cobre o arco 2013-2022 pela economia política. **André Singer é "
     "o único autor do cânone brasileiro que a coleta alcançou em acesso aberto**, e "
     "mesmo assim como organizador de coletânea, não em monografia"),
]:
    PROCEDENCIA["Fontes/14_Livros-brasileiros/" + _arq] = (
        _COLETA10, "literatura", "{} | {} | SERVE A: {}".format(_ref, _desloc, _serve))

# OS DOIS LIVROS DA TAREFA 10, entregues pelo pesquisador em 10/12/2026. Não
# ancoram registro: são análise contextual da conjuntura anterior ao ciclo, por
# decisão dele, e não compõem o codebook nem os elementos causais.
PROCEDENCIA["Fontes/14_Livros-brasileiros/SOLANO_O-odio-como-politica_Boitempo_2018.pdf"] = (
    "Entregue pelo pesquisador na raiz do repositório em 10/12/2026 e movido para esta "
    "pasta em 11/12/2026. Origem de aquisição não declarada ao projeto. COLETADO, NÃO "
    "LIDO: não ancora registro",
    "literatura",
    "SOLANO (org.). O ódio como política. São Paulo: Boitempo, 2018. SERVE A: análise "
    "contextual da conjuntura anterior ao ciclo (tarefa 10). A extração de texto do "
    "arquivo não encontrou página de créditos (189 páginas).")
PROCEDENCIA["Fontes/14_Livros-brasileiros/CAMPOS-MELLO_A-maquina-do-odio_Companhia-das-Letras_2020.pdf"] = (
    "Entregue pelo pesquisador na raiz do repositório em 10/12/2026 e movido para esta "
    "pasta em 11/12/2026. Origem de aquisição não declarada ao projeto. COLETADO, NÃO "
    "LIDO: não ancora registro",
    "literatura",
    "CAMPOS MELLO, Patrícia. A máquina do ódio. São Paulo: Companhia das Letras, 2020. "
    "ISBN 978-85-359-3362-8, conferido na página de créditos do arquivo (copyright 2020). "
    "ARQUIVO PARCIAL: 21 páginas, contra 296 que o catálogo da editora registra. "
    "SERVE A: análise contextual da conjuntura anterior ao ciclo (tarefa 10).")

# DUAS OBRAS DA CAMADA A, entregues pelo pesquisador em 11/12/2026 e lidas
# integralmente no mesmo dia. Ancoram registro: docs/analise/16, §14.11.
PROCEDENCIA["Fontes/05_Bibliografia-teorica/ALMEIDA_Opportunity-organizations-threat-induced-contention_American-Journal-of-Sociology-109-2_2003.pdf"] = (
    "Entregue pelo pesquisador na raiz do repositório em 11/12/2026 e movido para esta "
    "pasta no mesmo dia. Origem de aquisição não declarada ao projeto. O nome do arquivo "
    "(ajs_2003.pdf) e o tamanho coincidem com o PDF que a página pessoal de Almeida linka "
    "(my.theopenscholar.com/palmeida), que não declara direitos nem versão. LIDO "
    "INTEGRALMENTE, 56 folhas",
    "literatura",
    "ALMEIDA (2003). Opportunity organizations and threat-induced contention: protest waves "
    "in authoritarian settings. American Journal of Sociology 109(2): 345-400. Versão "
    "publicada, com cabeçalhos da revista na folha 1. SERVE A: contenção induzida por ameaça "
    "e onda de protesto (PT-09 e PT-12 pelo uso declarado na triagem; ficha 4).")
PROCEDENCIA["Fontes/05_Bibliografia-teorica/MEYER-STAGGENBORG_Movements-countermovements-political-opportunity_AJS-101-6_1996.pdf"] = (
    "PDF do JSTOR enviado pelo pesquisador em 13/12/2026 e copiado para Fontes/05 no mesmo dia. "
    "Carimbo de download de 13/12/2026 na folha 1; Licença JSTOR: uso acadêmico individual, "
    "redistribuição vedada — não vai ao remoto público (o *.pdf de Fontes/ já é ignorado pelo git).",
    "literatura",
    "MEYER, David S.; STAGGENBORG, Suzanne. Movements, countermovements, and the structure of "
    "political opportunity. American Journal of Sociology 101(6): 1628-1660, 1996. "
    "JSTOR 2782114. SERVE A: conceito de contramovimento e a estrutura de oportunidade política "
    "(proposições da seção de análise, ver docs/referencial). ",
)
PROCEDENCIA["Fontes/05_Bibliografia-teorica/MOTTA_Transnational-discursive-opportunities-GMOs_Social-Movement-Studies-14-5_2015.pdf"] = (
    "Entregue pelo pesquisador na raiz do repositório em 11/12/2026 e movido para esta "
    "pasta no mesmo dia. Origem de aquisição não declarada ao projeto. PDF da Taylor & "
    "Francis com carimbo de download da New York University, 30/04/2015, na folha 1. LIDO "
    "INTEGRALMENTE, 22 folhas, com referências",
    "literatura",
    "MOTTA, Renata (2014). Transnational discursive opportunities and social movement risk "
    "frames opposing GMOs. Social Movement Studies 14(5): 576-595. DOI 10.1080/14742837.2014.947253. "
    "Ano pelo próprio PDF: 'Published online: 13 Aug 2014' e 'To cite this article: (2014)', na "
    "folha 1. O fascículo 14(5) é de 2015 pelo registro do DOI (Crossref e OpenAlex), não pelo "
    "documento; o PDF é a versão on-line, sem a paginação do fascículo. SERVE A: oportunidade "
    "discursiva e quadro de risco (ficha 5).")

# QUATRO FONTES DA CAMADA A, entregues pelo pesquisador na raiz em 11/12/2026 e lidas
# integralmente no mesmo dia. Ancoram registro: docs/analise/16, §14.12.
PROCEDENCIA["Fontes/05_Bibliografia-teorica/CAMMAERTS_Protest-logics-mediation-opportunity-structure_European-Journal-of-Communication-27-2_2012.pdf"] = (
    "Entregue pelo pesquisador na raiz do repositório em 11/12/2026 e movido para esta "
    "pasta no mesmo dia. Origem de aquisição não declarada ao projeto. PDF da SAGE, versão "
    "publicada; a folha 1 traz só o bloco de endereços da versão online. LIDO INTEGRALMENTE, "
    "19 folhas, com o artigo nas folhas 2 a 19 (pp. 117-134)",
    "literatura",
    "CAMMAERTS, Bart (2012). Protest logics and the mediation opportunity structure. European "
    "Journal of Communication 27(2): 117-134. DOI 10.1177/0267323112441007. SERVE A: estrutura "
    "de oportunidade de mediação, cruzada com as lógicas de protesto (PT-50A; ficha 3).")
PROCEDENCIA["Fontes/05_Bibliografia-teorica/KOOPMANS_Missing-link-structure-agency_Mobilization-10-1_2005.pdf"] = (
    "Entregue pelo pesquisador na raiz do repositório em 11/12/2026 e movido para esta "
    "pasta no mesmo dia. Origem de aquisição não declarada ao projeto. PDF sem carimbo de "
    "origem no texto. LIDO INTEGRALMENTE, 17 folhas, pp. 19-35",
    "literatura",
    "KOOPMANS, Ruud (2005). The missing link between structure and agency: outline of an "
    "evolutionary approach to social movements. Mobilization 10(1): 19-33. DOI "
    "10.17813/maiq.10.1.t5767064661w2u34. SERVE A: o elo entre estrutura de oportunidade e "
    "ação (PT-01 e PT-05A; ficha 6).")
PROCEDENCIA["Fontes/05_Bibliografia-teorica/MACHAMER-DARDEN-CRAVER_Thinking-about-mechanisms_Philosophy-of-Science-67-1_2000.pdf"] = (
    "Entregue pelo pesquisador na raiz do repositório em 11/12/2026 e movido para esta "
    "pasta no mesmo dia. Origem de aquisição não declarada ao projeto. PDF com carimbo de "
    "download de 15/11/2016 em cada folha, com as condições de uso da University of Chicago "
    "Press; o endereço do carimbo não é reproduzido. LIDO INTEGRALMENTE, 25 folhas, pp. 1-25",
    "literatura",
    "MACHAMER, Peter; DARDEN, Lindley; CRAVER, Carl F. (2000). Thinking about mechanisms. "
    "Philosophy of Science 67(1): 1-25. DOI 10.1086/392759. SERVE A: a definição de mecanismo "
    "de que o codebook depende (ficha 2).")
PROCEDENCIA["Fontes/05_Bibliografia-teorica/WALDNER_Process-tracing-qualitative-causal-inference_Security-Studies-24-2_2015.pdf"] = (
    "Entregue pelo pesquisador na raiz do repositório em 11/12/2026 e movido para esta "
    "pasta no mesmo dia. Origem de aquisição não declarada ao projeto. PDF da Taylor & "
    "Francis com carimbo de download da UQ Library, de 16/07/2015, em cada folha; a folha 1 "
    "traz a capa de download. LIDO INTEGRALMENTE, 13 folhas, com o artigo nas folhas 2 a 13 "
    "(pp. 239-250)",
    "literatura",
    "WALDNER, David (2015). Process tracing and qualitative causal inference. Security Studies "
    "24(2): 239-250. DOI 10.1080/09636412.2015.1036624. SERVE A: o que a inferência de "
    "mecanismo pode e não pode afirmar (ficha 9).")

# O VOLUME INTEGRAL, que entrou em 08/10/2026 a noite no lugar dos oito offprints.
PROCEDENCIA["Fontes/14_Livros-brasileiros/"
            "FARIA-MARQUES_Giros-a-direita-volume-integral_SertaoCult_2020.pdf"] = (
    "Entregue pelo pesquisador em 08/10/2026 e, no mesmo dia, coletado por mim no "
    "depósito do IBICT (deposita/166) pela API REST do DSpace 7 — as duas cópias "
    "com SHA-256 idêntico. SUBSTITUI os oito offprints, que saíram do corpus. "
    "COLETADO, NÃO LIDO: não ancora registro",
    "literatura",
    "FARIA, Fabiano Godinho; MARQUES, Mauro Luiz Barbosa (orgs.). Giros à direita: "
    "análises e perspectivas sobre o campo líbero-conservador. Sobral: SertãoCult, "
    "2020, 256 p. — **SEM ISBN E SEM DOI DE VOLUME VERIFICÁVEIS NO ARQUIVO**: a "
    "palavra ISBN não ocorre nenhuma vez no texto extraído, a página de ficha "
    "catalográfica (PDF p. 6) só devolve o título, e o arquivo traz apenas os ONZE "
    "DOIs de capítulo. O slug 87429052 dos DOIs de capítulo SUGERE o ISBN "
    "978-65-87429-05-2, e é exatamente por isso que não vai declarado: derivar a "
    "cifra de um rótulo é o modo de falha deste projeto. A organização, essa sim, "
    "está verificada em primeira mão na PDF p. 4: “© 2020 copyright by Fabiano "
    "Godinho Faria & Mauro Luiz Barbosa Marques (Orgs.)” "
    "| PÁGINA IMPRESSA = PDF + 0, de p. 9 a p. 256, MEDIDO no texto integral. Os "
    "capítulos, com a página impressa que é também a do PDF: Apresentação dos "
    "organizadores (9); LÖWY, neofascismo e o caso Bolsonaro (13); RAMÍREZ, "
    "neoliberalismo e (neo)autoritarismo no cone sul (20); MONTENEGRO, "
    "ultraliberalismo autoritário e dependência (46); HOEVELER, reorganização da "
    "extrema direita latino-americana (71); LERNER, a direita unida em torno de "
    "Bolsonaro no Facebook (90); FARIA, a doutrina da guerra revolucionária e o "
    "delírio anticomunista da família Bolsonaro (122); TORRES, os primeiros 18 meses "
    "da política educacional do governo Bolsonaro (159); CAZETTA, a revolução a "
    "partir da extrema direita, AIB e Nacional Sindicalismo (174); COSTA FILHO, "
    "armas, literatura panfletária e antissemitismo em Gustavo Barroso (193); "
    "GENTILE, uma direita plural (222); MARQUES, um fantasma ronda o mundo, o "
    "fantasma de Gilead (241). Cada capítulo mantém o seu próprio DOI, no padrão "
    "10.35260/87429052p.<primeira>-<ultima>.2020 "
    "| SERVE A: PT-01, PT-02, PT-04, PT-05, PT-06, PT-08 e PT-12, por capítulos "
    "distintos. Os dois de maior valor declarado continuam sendo HOEVELER (p. 71), a "
    "peça do corpus mais próxima do mecanismo de difusão transnacional que PT-08 "
    "afirma, e pelo lado brasileiro; e LERNER (p. 90), candidata a dar âncora de "
    "primeira mão à infraestrutura digital que PT-06 nomeia e que von Bülow e Abers "
    "(2024) só reportam por citação de segunda mão")

# Eixo 14, SEGUNDO passo de 08/10/2026: os tres livros entregues pelo pesquisador,
# os mesmos que o Bunny Shield do books.scielo.org barrava ao curl. No fim do dia
# o pesquisador mandou LE-LOS, e o offset de cada um passou de A DETERMINAR a
# MEDIDO. A leitura foi PARCIAL e o que foi lido esta dito peca por peca abaixo.
#
# **UMA CORRECAO DE PROCEDENCIA QUE A LEITURA OBRIGOU, e e a 16a ocorrencia do
# modo de falha deste projeto.** A ficha que eu mesmo escrevi pela manha declarava
# Gurza Lavalle et al. (2018) como "o livro brasileiro de referencia sobre
# MOVIMENTO QUE ENTRA NO ESTADO, que e o mecanismo que PT-04 afirma". A leitura
# desmentiu a ficha: o livro nao cita Bolsonaro nenhuma vez, nao usa a palavra
# "direita" nenhuma vez e nao menciona junho de 2013 — zero, em busca normalizada
# com dobra de diacriticos e uniao de hifenizacao, com a linha de base provada
# (17 ocorrencias de "cooptacao" reproduzidas pelo probe). "Movimento que entra no
# Estado" em Gurza Lavalle et al. quer dizer encaixes institucionais construidos
# por movimentos de grupos marginalizados dentro da burocracia, entre 1985 e 2016;
# em PT-04 quer dizer um movimento de rua que ganha a eleicao presidencial. **As
# mesmas palavras, referentes diferentes** — e quem casou as palavras fui eu, numa
# ficha escrita antes de abrir o arquivo.
_ENTREGA10 = ("Entregue pelo pesquisador em 08/10/2026 — livro de acesso aberto que o "
              "Bunny Shield do books.scielo.org barrava ao curl. Verificado nos dois "
              "eixos no TEXTO INTEGRAL. LIDO EM PARTE em 08/10/2026, por ordem do "
              "pesquisador: ver o que foi lido no campo seguinte. NÃO ANCORA REGISTRO "
              "ainda — nenhuma âncora foi lançada nesta leitura, por decisão de não "
              "recodificar registro sem o pesquisador")
for _arq, _orig, _ref, _desloc, _serve in [
    ("LAVALLE-CARLOS-DOWBOR-SZWAKO_Movimentos-sociais-e-institucionalizacao_EdUERJ_2018.pdf",
     _ENTREGA10,
     "GURZA LAVALLE, Adrian; CARLOS, Euzeneia; DOWBOR, Monika; SZWAKO, José (orgs.). "
     "Movimentos sociais e institucionalização: políticas sociais, raça e gênero no Brasil "
     "pós-transição. Rio de Janeiro: EdUERJ, 2018, 411 p. ISBN 978-85-7511-479-7. "
     "DOI 10.7476/9788575114797",
     "PÁGINA IMPRESSA = PDF − 2, MEDIDO EM 08/10/2026 (PDF p. 11 = impressa 9). A ficha "
     "declara 411 impressas em 414 de PDF, e a diferença 3 NÃO é o offset",
     "**NÃO SERVE A PT-04 COMO A FICHA DA MANHÃ DIZIA.** Lido: Sumário e o capítulo de "
     "abertura, “Movimentos sociais, institucionalização e domínios de agência” (p. 21-42 "
     "impressas), mais varredura normalizada do volume inteiro. O que o livro DE FATO "
     "oferece a este projeto é outra coisa, e é mais incômoda: ele mostra que identificar "
     "institucionalização com desmobilização e cooptação é um DEFEITO da literatura "
     "estadunidense de movimentos sociais, e nomeia como responsáveis Tarrow (1997), "
     "McAdam, Tarrow e Tilly (2001) e Tilly e Tarrow (2007) — que são marco teórico "
     "declarado deste projeto (p. 37-38 impressas). Diz que desmobilização e cooptação são "
     "“possibilidades e não fatalidades” (p. 41 impressa). E abre explicitamente a "
     "abordagem a governos “de cunho regressivo, como o que seguiu ao impeachment da "
     "presidente Dilma Rousseff”, com a ressalva de que aí “as configurações mudam "
     "conforme a coalizão governante, cedendo passo a outros atores e outros encaixes” "
     "(p. 28 impressa). Isto é: licença para a pergunta, não resposta sobre o caso"),
    ("ABERS_Ativismo-institucional-criatividade-e-luta-na-burocracia_Editora-UnB_2021.pdf",
     _ENTREGA10,
     "ABERS, Rebecca Neaera (org.). Ativismo institucional: criatividade e luta na "
     "burocracia brasileira. Brasília: Editora UnB, 2021, 356 p. ISBN 978-65-5846-159-3. "
     "DOI 10.7476/9786558461593",
     "PÁGINA IMPRESSA = PDF − 2, MEDIDO EM 08/10/2026 (PDF p. 20 = impressa 18), "
     "confirmado também pelo rodapé de diagramação do InDesign, que traz a folha impressa",
     "PT-04 e PT-05, e com âncora CONCEITUAL nova para o corpus. Lido: Sumário e a "
     "introdução da organizadora, “Ação criativa, ativismo e lutas no interior do Estado” "
     "(p. 15-45 impressas). Abers afirma que “a mobilização de atores ideologicamente à "
     "direita deve também ser compreendida como ativismo” e que “causas contenciosas podem "
     "ser conservadoras” (p. 44 impressa), e que “com a vitória da extrema direita nas "
     "urnas, o contexto mudou profundamente” (p. 44 impressa). É a primeira peça do corpus "
     "a dizer, em livro brasileiro, que a mobilização à direita é ativismo — o que é "
     "pressuposto de PT-04 e nunca teve lastro. Sobre o período de PT-05: “a partir de "
     "2019, as possibilidades de agir em prol dos direitos sociais e ambientais de dentro "
     "das estruturas burocráticas se tornou muito mais difícil” (p. 45 impressa). E deixa "
     "ABERTA, como pergunta de pesquisa, a questão de “em que medida ativismo institucional "
     "à direita se diferencia do ativismo em defesa da inclusão política e social” (p. 45 "
     "impressa) — o projeto não pode tratar como respondido o que a autora declara aberto. "
     "A autora é a mesma Rebecca Neaera Abers de von Bülow e Abers (2024), que fechou PT-06"),
    ("MADEIRA-MARONA-DEL-RIO_Democracia-e-justica-na-America-Latina_EdUERJ_2022.pdf",
     _ENTREGA10,
     "MADEIRA, Lígia Mori; MARONA, Marjorie Corrêa; DEL RÍO, Andrés (orgs.). Democracia e "
     "justiça na América Latina: para onde vamos?. Rio de Janeiro: EdUERJ, 2022, 423 p. "
     "ISBN 978-65-87949-55-0. DOI 10.7476/9786587949550",
     "PÁGINA IMPRESSA = PDF − 2, MEDIDO EM 08/10/2026 (PDF p. 10 = impressa 8). A ficha "
     "declara 423 impressas em 427 de PDF, e a diferença 4 NÃO é o offset",
     "ARCO JUDICIAL — PT-02A, PT-03A a PT-06C, PT-05A — e também PT-05 e PT-12. Lido: "
     "Sumário e o capítulo 8, de Andrés del Río e André Rodrigues, “Os desafios dos "
     "Direitos Humanos em tempos distorcidos: milícia, militares e Justiça Militar no "
     "Brasil” (p. 251-282 impressas), escolhido por mapa de pertinência medido por "
     "capítulo. É a primeira literatura do corpus sobre judicialização na região, e o "
     "capítulo 8 documenta o apelo à intervenção militar AMARRADO A UMA DECISÃO JUDICIAL: "
     "um general da reserva declarou, em abril de 2018, que se o STF deixasse Lula solto e "
     "elegível, “só restará o recurso à reação armada. Aí é dever da Força Armada restaurar "
     "a ordem” (p. 254 impressa). Documenta ainda a Lei 13.491/2017, que levou à Justiça "
     "Militar o homicídio doloso de civis por militares (p. 256 impressa), e sustenta a "
     "tese de que “o bolsonarismo é uma ideologia política de caráter miliciano” (p. 268 "
     "impressa). O livro é de junho de 2022 e, naturalmente, não menciona 8 de janeiro: "
     "zero ocorrências, em busca normalizada"),
]:
    PROCEDENCIA["Fontes/14_Livros-brasileiros/" + _arq] = (
        _orig, "literatura", "{} | {} | SERVE A: {}".format(_ref, _desloc, _serve))


# Eixo 15 — literatura comparada sobre o 6 de janeiro de 2021, aberto em
# 08/10/2026. **DUAS PECAS, AS DUAS LIDAS, AS DUAS ANCORANDO PT-08** — que era o
# ultimo registro contextual do codebook e deixou de ser.
#
# O eixo nasce porque a lacuna de PT-08 nunca foi brasileira: era literatura
# comparada sobre os Estados Unidos, e nenhuma das dezoito pecas do eixo 13 a
# cobria -- nem Bastos e Recuero (2023), que trata do Congresso brasileiro e nao
# do Capitolio. As duas foram entregues pelo pesquisador depois que a coleta
# automatizada falhou: a MDPI por um interstitial do Akamai Bot Manager, a SAGE
# por nao ter o PDF em deposito algum.
_COMPARADO = ("Entregue pelo pesquisador em 08/10/2026 e LIDA NA FONTE no mesmo dia — "
              "artigo revisado por pares, acesso aberto. ANCORA PT-08 com página")
for _arq, _ref, _desloc, _serve in [
    ("CASTANEDA-JENKS_January-6th-and-de-democratization_Social-Sciences-12-4_2023.pdf",
     "CASTAÑEDA, Ernesto; JENKS, Daniel. 'January 6th and De-Democratization in the United "
     "States'. Social Sciences, v. 12, n. 4, art. 238, 2023. CC-BY. "
     "DOI 10.3390/socsci12040238",
     "SEM PAGINAÇÃO IMPRESSA, e a causa é nova no corpus: a MDPI pagina por NÚMERO DE "
     "ARTIGO (12(4):238), não por intervalo no fascículo, e o cabeçalho corrente é “Soc. "
     "Sci. 2023, 12, 238”. As páginas citadas são do PDF, e quem conferir pelo fascículo "
     "não encontra intervalo nenhum. Sexta variante de armadilha de numeração",
     "PT-08 — ancora o MECANISMO, e é a peça que fechou o registro: “The attack on congress "
     "to contest an election has now become a contentious performance that was used by the "
     "equivalent actors in Brazil on January 8, 2023” (PDF p. 10), com Steve Bannon nomeado "
     "como agente de transmissão. LIMITE DECLARADO NO REGISTRO: é UMA frase, de passagem, "
     "sem aparato de evidência do lado brasileiro"),
    ("CHEN-LUKITO-KOO_Comparing-the-StopTheSteal-movement-across-platforms_"
     "Social-Media-and-Society-9-3_2023.pdf",
     "CHEN, Bin; LUKITO, Josephine; KOO, Gyo Hyun. 'Comparing the #StopTheSteal Movement "
     "across Multiple Platforms: Differentiating Discourse on Facebook, Twitter, and "
     "Parler'. Social Media + Society, v. 9, n. 3, p. 1-13, 2023. CC BY-NC. "
     "DOI 10.1177/20563051231196879",
     "PÁGINA IMPRESSA = PDF + 0, offset LIDO no rótulo da própria página (a p. 2 imprime "
     "“2”, a p. 13 imprime “13”)",
     "PT-08 — ancora o EVENTO e o ENQUADRAMENTO: comparam 675.336 posts de Facebook, "
     "Twitter e Parler entre 1/09/2020 e 1/02/2021 aplicando a tipologia de enquadramentos "
     "de SNOW E BENFORD, que é marco teórico declarado deste projeto. **NÃO tratam do "
     "Brasil**: zero ocorrências de “Brazil”, “Bolsonaro” e “January 8”. TRÊS AUTORES, e o "
     "CSV da camada A nomeava zero"),
]:
    PROCEDENCIA["Fontes/15_Comparado-6-de-janeiro/" + _arq] = (
        _COMPARADO, "literatura", "{} | {} | SERVE A: {}".format(_ref, _desloc, _serve))

# O que falta coletar. Alimenta a aba Pendencias_Coleta e o script baixar_fontes.sh.
PENDENCIAS = [
    ("Decisão de transferência para a Papuda (15/01/2026)", "PT-59",
     "STF", "AWS WAF (cookie aws-waf-token)", "Média", "Hoje apoiado em notícia do portal do STF."),
    ("Decisão da prisão preventiva (22-25/11/2025)", "PT-58",
     "STF — busca de jurisprudência", "AWS WAF (cookie aws-waf-token)",
     "Alta", "Único registro de T+1 sem ancoragem. É o de melhor retorno: fato recente e verificável."),
    ('Balanço "Democracia Inabalada" (29/04/2026)', "PT-53; PT-61",
     "Assessoria de imprensa do STF", "Não indexado como PDF",
     "Alta", "Os dois registros foram rebaixados a 'A verificar' em 16/08/2026 por falta desta peça."),
    ("Decisão de transferência para a Papuda (15/01/2026)", "PT-59",
     "STF", "AWS WAF (cookie aws-waf-token)", "Média", "Hoje apoiado em notícia do portal do STF."),
    ("Prisão domiciliar humanitária — Execução Penal 169", "PT-60",
     "STF", "AWS WAF (cookie aws-waf-token)", "Média", "Hoje apoiado em notícia do portal do STF."),
    ("Laudos periciais do Instituto de Criminalística/PF", "PT-38",
     "Polícia Federal", "Provável restrição de acesso",
     "Baixa", "O livro oficial do STF cobre o essencial; o laudo daria o detalhamento por peça."),
    ("Sentença de 1ª instância de Moro (12/07/2017), inteiro teor", "PT-03A",
     "JFPR / e-proc", "Consulta processual",
     "Baixa", "O dispositivo já está transcrito no acórdão do TRF-4, p. 395. Não bloqueia nada."),
    ("Arquivamento em PDF das matérias da Agência Brasil", "PT-03D; PT-38; PT-12",
     "agenciabrasil.ebc.com.br", "Nenhum",
     "Média", "Registros ancorados só em URL. Arquivar preserva a evidência contra link rot."),
    ("Decisão sobre o Manchetômetro (Doxa/IESP-UERJ)", "—",
     "—", "Decisão do pesquisador",
     "Média", "Arquivo no corpus sem registro que o cite: ou vira registro de cobertura midiática, ou fica declarado como contexto."),
]

FILL_CAB = PatternFill("solid", fgColor="1F3864")
FONT_CAB = Font(bold=True, color="FFFFFF", size=10)
BORDA = Border(*[Side(style="thin", color="BFBFBF")] * 4)


def escrever_aba(ws, cabecalhos, linhas, larguras, congelar="A2"):
    ws.append(cabecalhos)
    for c in range(1, len(cabecalhos) + 1):
        cel = ws.cell(row=1, column=c)
        cel.fill, cel.font = FILL_CAB, FONT_CAB
        cel.alignment = Alignment(vertical="center", horizontal="left", wrap_text=True)
    for linha in linhas:
        ws.append(linha)
    for r in range(2, ws.max_row + 1):
        for c in range(1, len(cabecalhos) + 1):
            cel = ws.cell(row=r, column=c)
            cel.alignment = Alignment(vertical="top", wrap_text=True)
            cel.border = BORDA
    for i, larg in enumerate(larguras, start=1):
        ws.column_dimensions[get_column_letter(i)].width = larg
    ws.row_dimensions[1].height = 30
    ws.freeze_panes = congelar
    ws.auto_filter.ref = "A1:{}{}".format(get_column_letter(len(cabecalhos)), ws.max_row)


def main():
    dados = json.loads(JSON_IN.read_text(encoding="utf-8"))
    eventos = dados["eventos"]
    campos = list(CABECALHOS.keys())

    # ---------------------------------------------------------------- CSV ----
    # utf-8-sig: o Excel pt-BR abre com acentuação correta sem assistente.
    with CSV_OUT.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh, quoting=csv.QUOTE_ALL, lineterminator="\n")
        w.writerow(CABECALHOS.values())
        for ev in eventos:
            w.writerow([ev.get(c) or "" for c in campos])
    print("CSV  : {} linhas x {} colunas".format(len(eventos), len(campos)))

    # --------------------------------------------------------------- XLSX ----
    wb = Workbook()

    ws = wb.active
    ws.title = "Codebook"
    escrever_aba(
        ws, list(CABECALHOS.values()),
        [[ev.get(c) or "" for c in campos] for ev in eventos],
        [9, 16, 17, 26, 34, 26, 32, 28, 40, 22, 60, 34, 40, 22, 34, 20, 40],
        congelar="B2",
    )

    escrever_aba(
        wb.create_sheet("Dicionario"),
        ["Campo", "Definição", "Tipo", "Vocabulário admitido", "Origem do dado"],
        [list(d) for d in DICIONARIO],
        [20, 66, 16, 46, 30],
    )

    # Inventário: um arquivo por linha, com os registros que o citam.
    cita = defaultdict(list)
    for ev in eventos:
        for p in (ev.get("fonte_local") or "").split("; "):
            if p.strip():
                cita[p.strip()].append(ev["id"])

    try:
        from PyPDF2 import PdfReader
    except ImportError:
        PdfReader = None

    inventario = []
    for raiz, _, arquivos in os.walk(RAIZ / "Fontes"):
        for nome in sorted(arquivos):
            abs_p = Path(raiz) / nome
            rel = abs_p.relative_to(RAIZ).as_posix()
            if nome.upper().startswith("LEIA-ME"):
                continue
            paginas = ""
            if nome.lower().endswith(".pdf") and PdfReader:
                try:
                    paginas = len(PdfReader(str(abs_p)).pages)
                except Exception:
                    paginas = "erro"
            origem, tipo, obs = PROCEDENCIA.get(rel, ("—", "não declarado", ""))
            regs = cita.get(rel, [])
            inventario.append([
                rel, paginas, tipo, origem,
                ", ".join(regs) if regs else "— sem registro vinculado —",
                len(regs), obs,
            ])
    inventario.sort(key=lambda r: (-r[5], r[0]))
    escrever_aba(
        wb.create_sheet("Inventario_Fontes"),
        ["Arquivo", "Páginas", "Natureza", "Procedência", "Registros que citam", "Nº registros", "Observação"],
        inventario, [62, 10, 16, 44, 40, 12, 58],
    )

    escrever_aba(
        wb.create_sheet("Pendencias_Coleta"),
        ["Peça faltante", "Registro(s)", "Via", "Bloqueio", "Prioridade", "Observação"],
        [list(p) for p in PENDENCIAS], [48, 18, 30, 40, 12, 62],
    )

    wb.save(XLSX_OUT)
    print("XLSX : {} abas — {}".format(len(wb.sheetnames), ", ".join(wb.sheetnames)))
    print("       Inventario_Fontes: {} arquivos".format(len(inventario)))
    naodecl = [r[0] for r in inventario if r[2] == "não declarado"]
    if naodecl:
        print("       AVISO — procedência não declarada: {}".format(len(naodecl)))
        for n in naodecl:
            print("         ! " + n)
    # 'preprint' entra aqui porque literatura sobre a cobertura é objeto de
    # análise, não fonte de evento: não deve ancorar registro nenhum.
    orfaos = [r[0] for r in inventario
              if r[5] == 0 and r[2] not in ("bibliografia", "não citável", "preprint",
                                            "duplicata", "peça de divulgação",
                                            "catalogação", "arquivamento web")]
    print("       sem registro vinculado (fora bibliografia): {}".format(len(orfaos)))
    for o in orfaos:
        print("         - " + o)


if __name__ == "__main__":
    main()
