# -*- coding: utf-8 -*-
"""TAREFA 15 — o manifesto do corpus: reprodutivel sem ser redistribuivel.

O problema que este arquivo resolve. A auditoria de licenca mostrou que **27 das
40 pecas de literatura do corpus nao podem ser redistribuidas** -- duas declaram
todos os direitos reservados no proprio arquivo, e entre as 25 sem declaracao
estao livros da Cambridge, da Wiley-Blackwell, da Vozes e da Companhia das
Letras. Logo o corpus nao vai a remoto publico, e a pergunta passa a ser: **como
alguem verifica esta pesquisa sem receber os arquivos?**

ERRATA DE 21/10/2026, E ELA DESMENTE O PARAGRAFO ACIMA. Medido pela API do
GitHub: o remoto deste repositorio -- gustavopaccelli/Manifesta-es-8-de-Janeiro
-- e PUBLICO, tem 244 MB e foi empurrado em 20/10/2026, e os 65 PDFs do corpus
sao versionados em git. **O corpus ESTA num remoto publico**, e a frase "logo o
corpus nao vai a remoto publico" era asserção sem lastro, escrita aqui e nunca
conferida. Entre as pecas publicamente acessiveis estao 4 de licenca RESERVADA e
25 sem declaracao. O manifesto segue valendo como instrumento de
verificabilidade sem redistribuicao -- mas a premissa de que a redistribuicao
nao acontece e falsa, e a decisao sobre o que fazer com isso e do pesquisador
(item 74.6 da agenda).

Com o manifesto. Para cada peca: caminho, SHA-256, paginas, bytes, classe de
licenca lida NO arquivo, e a rota de obtencao declarada em PROCEDENCIA. Quem
quiser conferir uma ancora obtem a peca pela rota, compara o SHA-256 e abre a
pagina. **A verificabilidade nao depende da redistribuicao.**

E o manifesto serve a um segundo proposito, que vale por si: **detectar
corrupcao silenciosa do corpus**. Um PDF que muda de bytes sem mudar de nome
quebraria toda ancora que depende dele, e hoje nada acusaria. A checagem 8 de
verificar_integridade.py compara o corpus com este manifesto.

Regera com:  python scripts/gerar_manifesto_corpus.py
"""
import csv
import glob
import hashlib
import io
import json
import os
import sys
import warnings

import pypdf

warnings.filterwarnings("ignore")
RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
os.chdir(RAIZ)
sys.path.insert(0, "scripts")

from auditar_licencas import FORA_DA_DOCUMENTAL, classifica  # noqa: E402
from gerar_codebook import PROCEDENCIA                       # noqa: E402

SAIDA = "Fontes/MANIFESTO-CORPUS.csv"
CODEBOOK = "process_tracing_8jan_eventos.json"
CAMPOS = ["caminho", "sha256", "paginas", "bytes", "licenca_declarada",
          "variante", "eixo", "documental", "procedencia"]


def sha256(cam):
    h = hashlib.sha256()
    with io.open(cam, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def ancoras_nao_pdf():
    """Os arquivos NAO-PDF que ancoram registro, lidos do `fonte_local`.

    ACRESCENTADO EM 16/10/2026, item 62, e o buraco que ele fecha foi achado
    dentro da propria nota que se apoiava nele. A `nota_auditoria` de PT-19A
    declarava, desde 15/10, que "a ancora e o arquivo inteiro, cujo SHA-256 a
    checagem 8 do ciclo vigia" -- e este gerador varria `Fontes/**/*.pdf`. O
    manifesto tinha 63 pecas, TODAS PDF: os dois arquivos nao-PDF que ancoram
    registro (o `.md` do NetLab em PT-19A e o `.html` do acordao do TSE em
    PT-03E) nao eram vigiados por nada. **Garantia declarada que ninguem
    confere e o modo de falha batizado deste projeto.**

    O conjunto sai do codebook, nao de lista a mao: anexo nao-PDF novo entra no
    manifesto no primeiro ciclo, ou a checagem 8 acusa "em disco e fora do
    manifesto". E o recorte e `fonte_local` porque e o que define ancora --
    LEIA-ME, bibliografia e .docx de teoria nao ancoram registro nenhum, e
    vigiar byte deles seria ruido.
    """
    dados = json.loads(io.open(CODEBOOK, encoding="utf-8").read())
    caminhos = set()
    for ev in dados["eventos"]:
        for p in (ev.get("fonte_local") or "").split(";"):
            p = p.strip().replace("\\", "/")
            if p and not p.lower().endswith(".pdf") and os.path.exists(p):
                caminhos.add(p)
    return sorted(caminhos)


CACHE = "data/cache_licenca.json"


def receita_do_classificador():
    """A versao da receita E O HASH DO CLASSIFICADOR, e isso e de proposito.

    Versao escrita a mao so invalida o cache quando alguem lembra de a mudar
    -- e a licao desta casa e que **a garantia que ninguem confere e a que
    falha**. Com o hash do arquivo, editar `classifica()` invalida o cache
    inteiro sozinho, ao preco de um recalculo medido em 46s.
    """
    import auditar_licencas as _al
    bruto = io.open(_al.__file__, "rb").read()
    return hashlib.sha256(bruto).hexdigest()[:16]


def classifica_em_cache(cam, sha, cache, receita):
    """`classifica()` memorizada pelo SHA-256 da peca.

    O SHA e o que decide se a resposta ainda vale: peca que muda de bytes
    reclassifica sozinha. **O cache nunca pode guardar valor que
    `classifica()` nao produziu** -- e essa e a diferenca entre ele e o que
    aconteceu ao manifesto ate 05/11/2026, que trazia dez campos de origem
    nenhuma.
    """
    chave = "%s|%s" % (receita, sha)
    posto = cache.get(chave)
    if posto:
        return posto["cls"], posto["var"], posto["n"]
    cls, var, n = classifica(cam)
    cache[chave] = {"cls": cls, "var": var, "n": n}
    return cls, var, n


def main():
    pdfs = sorted(p.replace("\\", "/") for p in
                  glob.glob("Fontes/**/*.pdf", recursive=True))
    _receita = receita_do_classificador()
    try:
        _cache = json.loads(io.open(CACHE, encoding="utf-8").read())
    except (OSError, ValueError):
        _cache = {}
    # So as chaves da receita corrente sobrevivem: cache que acumula
    # receitas velhas cresce sem fim e esconde o custo da invalidacao.
    _cache = {k: v for k, v in _cache.items()
              if k.startswith(_receita + "|")}
    linhas = []
    for cam in pdfs:
        eixo = cam.split("/")[1]
        doc = eixo not in FORA_DA_DOCUMENTAL
        sha = sha256(cam)
        cls, var, n = classifica_em_cache(cam, sha, _cache, _receita)
        if doc and cls in ("SEM", "ABERTA"):
            cls = "ATO OFICIAL"
        proc = PROCEDENCIA.get(cam)
        # A procedencia e a ROTA: e o que permite a outra pessoa obter a peca.
        rota = (proc[0] if proc else "NAO DECLARADA").replace("\n", " ")
        linhas.append({
            "caminho": cam,
            "sha256": sha,
            "paginas": n,
            "bytes": os.path.getsize(cam),
            "licenca_declarada": cls,
            "variante": var,
            "eixo": eixo,
            "documental": "sim" if doc else "nao",
            "procedencia": rota,
        })

    nao_pdf = ancoras_nao_pdf()
    for cam in nao_pdf:
        eixo = cam.split("/")[1]
        doc = eixo not in FORA_DA_DOCUMENTAL
        proc = PROCEDENCIA.get(cam)
        rota = (proc[0] if proc else "NAO DECLARADA").replace("\n", " ")
        linhas.append({
            "caminho": cam,
            "sha256": sha256(cam),
            # paginas = 0 nao e "zero paginas": e NAO PAGINADO. Fica 0 e nao
            # vazio porque `medir_corpus` soma esta coluna com int().
            "paginas": 0,
            "bytes": os.path.getsize(cam),
            # NAO herda o "ATO OFICIAL" que o laco dos PDFs aplica por padrao a
            # peca documental: `classifica` abre PDF, de modo que aqui a licenca
            # nao foi lida no arquivo -- e o post do NetLab nao e ato oficial
            # nenhum. Declarar o que nao se conferiu era o erro a evitar.
            "licenca_declarada": "NAO CONFERIDA (nao-PDF)",
            "variante": "",
            "eixo": eixo,
            "documental": "sim" if doc else "nao",
            "procedencia": rota,
        })
    io.open(CACHE, "w", encoding="utf-8", newline="\n").write(
        json.dumps(_cache, ensure_ascii=False, indent=2,
                   sort_keys=True) + "\n")

    linhas.sort(key=lambda l: l["caminho"])

    with io.open(SAIDA, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=CAMPOS)
        w.writeheader()
        w.writerows(linhas)

    sem_rota = [l for l in linhas if l["procedencia"] == "NAO DECLARADA"]
    print("%s: %d peças" % (SAIDA, len(linhas)))
    print("  %d PDFs + %d âncora(s) não-PDF (%s)"
          % (len(pdfs), len(nao_pdf),
             ", ".join(c.rsplit("/", 1)[-1] for c in nao_pdf) or "nenhuma"))
    # A cifra documental DESTE arquivo nao e a linha de base da checagem 6 e, a
    # partir de 16/10/2026, as duas nao coincidem mais: a checagem 6 mede 22
    # PDFs / 6.951 p. varrendo o DISCO so por PDF, e aqui entram tambem as
    # ancoras nao-PDF. Duas medidas de nomes parecidos e recortes diferentes e o
    # modo de falha batizado deste projeto -- por isso a linha diz o recorte.
    print("  %d documentais (dos quais %d não-PDF — a linha de base da checagem 6"
          " é de PDF: 23 / 6.970 p.), %d de literatura"
          % (sum(1 for l in linhas if l["documental"] == "sim"),
             sum(1 for l in linhas if l["documental"] == "sim" and not l["paginas"]),
             sum(1 for l in linhas if l["documental"] == "nao")))
    print("  %.0f MB no total" % (sum(l["bytes"] for l in linhas) / 1e6))
    if sem_rota:
        # O %d nasceu sem argumento em 13/10/2026 e imprimia o proprio marcador:
        # o aviso funcionava, a cifra nao existia. Corrigido na rodada seguinte.
        print("  ! %d peça(s) SEM rota declarada em PROCEDENCIA — quem for conferir"
              % len(sem_rota))
        print("    esta pesquisa não teria como obtê-las:")
        for l in sem_rota:
            print("      %s" % l["caminho"])
    else:
        print("  OK — toda peça tem rota de obtenção declarada")
    # GUARDA DE BYTE DO NAO-PDF FORA DO MANIFESTO (decidida em 13/12/2026, pelo pesquisador:
    # "resolva"). Gold e Peña fica fora do manifesto por recorte deliberado (seção 11.5 do
    # doc. 12), mas o byte dele passa a ser vigiado por hash fixado aqui. Trocar o arquivo
    # sem trocar este hash reprova o ciclo; trocar o hash é decisão registrada aqui.
    GOLD_PENA = "Fontes/12_Camada-T-1_Literatura/GOLD-PENA_Rise-of-the-contentious-right_LAPS-63-3_2021_versao-aceita.md"
    GOLD_PENA_SHA256 = "cdff68c52e0f54b90ba136285de56929beb7385d354d75c0904885632ebf9100"
    if sha256(GOLD_PENA) != GOLD_PENA_SHA256:
        print("FALHA: %s mudou de byte — o hash fixado é %s" % (GOLD_PENA, GOLD_PENA_SHA256))
        return 1
    print("  OK — byte de Gold e Peña confere com o hash fixado")
    return 0


if __name__ == "__main__":
    sys.exit(main())
