"""Acesso somente leitura aos registros de trabalho e ao corpus.

Cada leitura valida o esquema contra uma constante declarada aqui e para na
primeira divergência com CorpusDivergente, para que o ciclo pare em vez de
seguir com um dado que ninguém conferiu.

Todas as funções aceitam `raiz`: a pasta do repositório onde estão os
arquivos. O padrão é a raiz deste repositório; passe outra para ler uma cópia.
"""
import csv
import io
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

# Caminhos relativos à raiz. Lista manual: quando um arquivo muda de lugar,
# esta tabela precisa acompanhar.
_LEDGER = "data/ordem_de_ataque.json"
_DECISOES = "data/decisoes_abertas.json"
_CODEBOOK = "process_tracing_8jan_eventos.json"
_MANIFESTO = "Fontes/MANIFESTO-CORPUS.csv"

# Campos obrigatórios de cada fonte. Lista manual: quando o JSON ou o CSV
# muda de versão, esta constante precisa acompanhar.
CAMPOS_LEDGER = ("tarefas", "antes", "depois")
CAMPOS_DECISOES = ("decisoes", "antes", "depois")
CAMPOS_CODEBOOK = ("metadados", "eventos")
COLUNAS_MANIFESTO = ("caminho", "sha256", "documental", "procedencia")


class CorpusDivergente(Exception):
    """O arquivo lido não tem o esquema declarado aqui."""


def _caminho(raiz, relativo):
    return Path(raiz if raiz is not None else RAIZ) / relativo


def _ler(caminho, campos):
    dados = json.loads(io.open(str(caminho), encoding="utf-8").read())
    ausentes = [c for c in campos if c not in dados]
    if ausentes:
        raise CorpusDivergente(
            "%s sem os campos %s" % (caminho.name, ", ".join(ausentes)))
    return dados


def ledger(raiz=None):
    """Registro de tarefas abertas da ordem de ataque."""
    return _ler(_caminho(raiz, _LEDGER), CAMPOS_LEDGER)


def decisoes(raiz=None):
    """Registro de decisões pendentes do pesquisador."""
    return _ler(_caminho(raiz, _DECISOES), CAMPOS_DECISOES)


def codebook(raiz=None):
    """O codebook: metadados e os eventos codificados."""
    return _ler(_caminho(raiz, _CODEBOOK), CAMPOS_CODEBOOK)


def manifesto(raiz=None):
    """Uma lista de dicionários, uma linha por peça do corpus.

    Lê com utf-8-sig porque o CSV traz BOM na primeira coluna.
    """
    caminho = _caminho(raiz, _MANIFESTO)
    with io.open(str(caminho), encoding="utf-8-sig", newline="") as fh:
        linhas = list(csv.DictReader(fh))
    if not linhas:
        raise CorpusDivergente("%s sem linhas" % caminho.name)
    ausentes = [c for c in COLUNAS_MANIFESTO if c not in linhas[0]]
    if ausentes:
        raise CorpusDivergente(
            "%s sem as colunas %s" % (caminho.name, ", ".join(ausentes)))
    return linhas
