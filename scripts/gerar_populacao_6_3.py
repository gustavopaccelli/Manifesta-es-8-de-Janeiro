#!/usr/bin/env python3
"""A população fora do 6.3 (decisão D2, agenda item 112).

Os 61 pedidos de indiciamento do capítulo 6.3 da CPMI do 8 de Janeiro são a
composição (a) decidida em 09/12/2026: 26 + 9 + 7 + 16 + 3. Os nomes da nota
da PF (PT-65) que NÃO estão entre os 61 formam uma população separada, rotulada
"fora do 6.3": não somam aos 61 e não contam como responsabilizados pelo 6.3.

Entradas, ambas versionadas:
  data/processed/pedidos_cpmi_6_3.csv   os 61 pedidos, cada um com a subseção
                                        que o sustenta (PDF da CPMI, págs. 808
                                        a 895; o PDF fica fora do git)
  Fontes/09_Arquivamento-web/PF-nota_2024-11-21_Lista-de-indiciados_PT-65.html

Saída: data/processed/populacao_fora_do_6_3.csv, uma linha por nome da nota que
não está entre os 61. A última coluna diz se o nome aparece em OUTRA peça medida:
os registros PT-63 a PT-80 e as páginas da pasta 09 com esses identificadores,
menos a própria nota da PF, que é a fonte da lista. A comparação é pelo nome
completo, sem caixa nem acento.

Uso:  python scripts/gerar_populacao_6_3.py
A checagem 12 de verificar_integridade.py recalcula a população e falha se a
saída gravada divergir: quem muda uma entrada regera a saída.
"""
import csv
import html
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PEDIDOS = RAIZ / "data/processed/pedidos_cpmi_6_3.csv"
NOTA_PF = RAIZ / "Fontes/09_Arquivamento-web/PF-nota_2024-11-21_Lista-de-indiciados_PT-65.html"
PASTA_09 = RAIZ / "Fontes/09_Arquivamento-web"
LEDGER = RAIZ / "process_tracing_8jan_eventos.json"
SAIDA = RAIZ / "data/processed/populacao_fora_do_6_3.csv"
CABECALHO = ["n_pf", "nome_pf", "populacao", "citado_em_outra_peca"]
ROTULO = "fora do 6.3"
FONTE_DA_LISTA = 65  # PT-65, a nota da PF

# Subseções do 6.3 por grupo. Individuais: 6.3.1 a 6.3.14 e 6.3.17 a 6.3.24.
INDIVIDUAIS = {"6.3.%d" % k for k in [*range(1, 15), *range(17, 25)]}
MBVA = {"6.3.29.1", "6.3.29.2", "6.3.29.3"}
GRUPO_DE = {"6.3.15.2": "gsi", "6.3.16.2": "pmdf", "6.3.30": "condenados"}
COMPOSICAO = Counter({"individual": 26, "gsi": 9, "pmdf": 7, "mbva": 16, "condenados": 3})


def tira(s):
    """Caixa, acento e espaçamento não contam: é a comparação por nome completo."""
    return " ".join(unicodedata.normalize("NFKD", s).encode("ascii", "ignore")
                    .decode("ascii").lower().split())


def grupo(sub):
    if sub in INDIVIDUAIS:
        return "individual"
    if sub in MBVA:
        return "mbva"
    return GRUPO_DE.get(sub, "fora da composição")


def pedidos():
    """Os 61 pedidos, com a composição (a) conferida: 26 + 9 + 7 + 16 + 3."""
    with open(PEDIDOS, encoding="utf-8", newline="") as f:
        linhas = list(csv.DictReader(f))
    contagem = Counter(grupo(l["subsecao"]) for l in linhas)
    if contagem != COMPOSICAO:
        raise ValueError("pedidos do 6.3 fora da composição (a): {}".format(dict(contagem)))
    return linhas


def indiciados_pf():
    """Os 37 nomes numerados da nota da PF, na ordem em que a nota os dá."""
    raw = NOTA_PF.read_bytes().decode("utf-8", "ignore")
    raw = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw, flags=re.S | re.I)
    raw = re.sub(r"<(br|p|li|div|h\d|tr|td)[^>]*>", "\n", raw, flags=re.I)
    texto = html.unescape(re.sub(r"<[^>]+>", " ", raw))
    linhas = [" ".join(l.split()) for l in texto.splitlines() if l.strip()]
    for i in range(len(linhas) - 36):
        bloco = linhas[i:i + 37]
        if all(bloco[k].startswith("%d. " % (k + 1)) for k in range(37)):
            return [(k + 1, bloco[k][len("%d. " % (k + 1)):]) for k in range(37)]
    raise ValueError("a nota da PF não traz 37 nomes numerados em sequência")


def pecas_medidas():
    """Texto das peças em que um nome conta como citação: os registros PT-63 a
    PT-80 e as páginas da pasta 09 com esses identificadores, menos a nota da PF,
    que é a fonte da lista e citaria os 27 de cara."""
    textos = []
    for e in json.loads(LEDGER.read_text(encoding="utf-8"))["eventos"]:
        m = re.fullmatch(r"PT-(\d+)", e.get("id", ""))
        if m and 63 <= int(m.group(1)) <= 80 and int(m.group(1)) != FONTE_DA_LISTA:
            textos.append(json.dumps(e, ensure_ascii=False))
    for p in sorted(PASTA_09.iterdir()):
        if p.name == NOTA_PF.name or not re.search(r"_PT-(6[3-9]|7\d|80)\.(html|md)$", p.name):
            continue
        raw = p.read_bytes().decode("utf-8", "ignore")
        if p.suffix == ".html":
            raw = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw, flags=re.S | re.I)
            raw = re.sub(r"<[^>]+>", " ", raw)
        textos.append(html.unescape(raw))
    return " ".join(tira(t) for t in textos)


def populacao():
    """Os nomes da nota da PF que não estão entre os 61: (n_pf, nome, citado)."""
    dentro = {tira(l["nome"]) for l in pedidos()}
    medidas = pecas_medidas()
    return [(n, nome, "sim" if tira(nome) in medidas else "não")
            for n, nome in indiciados_pf() if tira(nome) not in dentro]


def conferencia():
    """Para a checagem 12: (nomes na nota, fora do 6.3, citados fora, divergências)."""
    fora = populacao()
    recalc = [[str(n), nome, ROTULO, cit] for n, nome, cit in fora]
    with open(SAIDA, encoding="utf-8", newline="") as f:
        lido = list(csv.reader(f))
    div = [] if lido == [CABECALHO] + recalc else [
        "{} diverge do recálculo: rode python scripts/gerar_populacao_6_3.py".format(SAIDA.name)]
    return len(indiciados_pf()), len(fora), sum(x[2] == "sim" for x in fora), div


def escreve(fora):
    with open(SAIDA, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(CABECALHO)
        w.writerows([[str(n), nome, ROTULO, cit] for n, nome, cit in fora])


def main():
    fora = populacao()
    escreve(fora)
    n_pf = len(indiciados_pf())
    print("nota da PF: {} nomes; entre os 61: {}; fora do 6.3: {}, dos quais {} citados "
          "em outra peça medida. Gravado: {}".format(
              n_pf, n_pf - len(fora), len(fora), sum(x[2] == "sim" for x in fora),
              SAIDA.relative_to(RAIZ).as_posix()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
