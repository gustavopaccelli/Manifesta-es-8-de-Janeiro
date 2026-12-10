#!/usr/bin/env python3
"""A população fora do 6.3 (decisão D2, agenda item 112).

Os 61 pedidos de indiciamento do capítulo 6.3 da CPMI do 8 de Janeiro são a
composição (a) decidida em 09/12/2026: 26 + 9 + 7 + 16 + 3. Três outras peças
nomeiam pessoas: a nota da PF (PT-65), a denúncia da PGR (PT-66, PET 12.100) e
o julgamento do STF (PT-74). Cada pessoa dessas listas que NÃO está entre os 61
é uma linha de "fora do 6.3". Não soma aos 61 e não conta como responsabilizada
pelo 6.3.

Entradas, todas versionadas (os PDFs ficam fora do git, como os pedidos):
  data/processed/pedidos_cpmi_6_3.csv               os 61 pedidos
  Fontes/09_Arquivamento-web/PF-nota_...PT-65.html  37 nomes numerados
  data/processed/denunciados_pgr_pet_12100.csv      34 nomes (PDF da PGR)
  data/processed/julgados_stf_pt74.csv              31 nomes e situação (página do STF)

Identidade. A mesma pessoa pode vir com grafias diferentes: o STF escreve
"Walter Braga Netto"; a PGR, "Walter Souza Braga Netto". Duas grafias são a
mesma pessoa quando são iguais depois de normalizadas (caixa, acento, "Jr." e
"Júnior"), ou quando os tokens de uma estão em ordem na outra. Mais de um
candidato interrompe o gerador. Todo vínculo que não é grafia idêntica sai na
saída de main(), para revisão.

Presença. "citado_em_outra_peca" é sim quando uma grafia da pessoa aparece numa
peça medida (registros PT-63 a PT-80 e páginas da pasta 09 com esses
identificadores) que não seja fonte de uma das listas em que ela está. Forma
curta só conta se estiver em FORMAS_DECIDIDAS. Homônimos não são desfeitos: uma
grafia curta pode casar com outra pessoa.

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
PGR = RAIZ / "data/processed/denunciados_pgr_pet_12100.csv"
STF = RAIZ / "data/processed/julgados_stf_pt74.csv"
PASTA_09 = RAIZ / "Fontes/09_Arquivamento-web"
NOTA_PF = PASTA_09 / "PF-nota_2024-11-21_Lista-de-indiciados_PT-65.html"
JULGAMENTO = PASTA_09 / "STF-noticias_2025-12-17_Julgamentos-concluidos_PT-74.html"
LEDGER = RAIZ / "process_tracing_8jan_eventos.json"
SAIDA = RAIZ / "data/processed/populacao_fora_do_6_3.csv"
CABECALHO = ["n", "nome", "listas", "grafias", "populacao", "citado_em_outra_peca"]
ROTULO = "fora do 6.3"
ORDEM = ["PF", "PGR", "STF"]
# Peças que são a própria fonte de cada lista: não contam como citação dos seus nomes.
FONTES = {"PF": {"PT-65", NOTA_PF.name}, "PGR": {"PT-66"}, "STF": {"PT-74", JULGAMENTO.name}}
# Formas curtas que o pesquisador decidiu contar como grafia de uma pessoa, só na
# presença (10/12/2026: a carta rogatória de PT-74 nomeia Paulo Renato só como
# "Paulo Figueiredo"). Não entram na identidade. Chave: nome completo normalizado;
# cada forma tem de aparecer numa peça medida (guarda em monta()).
FORMAS_DECIDIDAS = {"paulo renato de oliveira figueiredo filho": ["Paulo Figueiredo"]}

# Subseções do 6.3 por grupo. Individuais: 6.3.1 a 6.3.14 e 6.3.17 a 6.3.24.
INDIVIDUAIS = {"6.3.%d" % k for k in [*range(1, 15), *range(17, 25)]}
MBVA = {"6.3.29.1", "6.3.29.2", "6.3.29.3"}
GRUPO_DE = {"6.3.15.2": "gsi", "6.3.16.2": "pmdf", "6.3.30": "condenados"}
COMPOSICAO = Counter({"individual": 26, "gsi": 9, "pmdf": 7, "mbva": 16, "condenados": 3})


def tira(s):
    """Caixa, acento e espaçamento não contam; "Jr." e "Júnior" são a mesma grafia."""
    s = " ".join(unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii").lower().split())
    return re.sub(r"\bjr\.?", "junior", s)


def chaves(nome):
    return tuple(tira(nome).split())


def em_ordem(curto, longo):
    """Os tokens de `curto` aparecem, nesta ordem, em `longo`."""
    it = iter(longo)
    return all(t in it for t in curto)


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


def texto_html(p):
    raw = p.read_bytes().decode("utf-8", "ignore")
    raw = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw, flags=re.S | re.I)
    raw = re.sub(r"<(br|p|li|div|h\d|tr|td)[^>]*>", "\n", raw, flags=re.I)
    return html.unescape(re.sub(r"<[^>]+>", " ", raw))


def indiciados_pf():
    """Os 37 nomes numerados da nota da PF, na ordem em que a nota os dá."""
    linhas = [" ".join(l.split()) for l in texto_html(NOTA_PF).splitlines() if l.strip()]
    for i in range(len(linhas) - 36):
        bloco = linhas[i:i + 37]
        if all(bloco[k].startswith("%d. " % (k + 1)) for k in range(37)):
            return [bloco[k][len("%d. " % (k + 1)):] for k in range(37)]
    raise ValueError("a nota da PF não traz 37 nomes numerados em sequência")


def denunciados_pgr():
    """Os 34 nomes da denúncia da PGR (PT-66), extraídos do PDF e versionados."""
    with open(PGR, encoding="utf-8", newline="") as f:
        nomes = [l["nome"] for l in csv.DictReader(f)]
    if len(nomes) != 34 or len({chaves(n) for n in nomes}) != 34:
        raise ValueError("a lista da PGR não tem 34 pessoas distintas")
    return nomes


def julgados_stf():
    """Os 31 nomes do julgamento (PT-74) com a situação; conferidos contra a página."""
    with open(STF, encoding="utf-8", newline="") as f:
        linhas = list(csv.DictReader(f))
    pagina = tira(texto_html(JULGAMENTO))
    m = re.search(r"foram julgadas (\d+) pessoas, resultando em (\d+) condenacoes", pagina)
    if not m:
        raise ValueError("a página do STF não traz o total de julgados")
    total, cond = int(m.group(1)), int(m.group(2))
    cont = Counter(l["situacao"] for l in linhas)
    if len(linhas) != total or cont["condenado"] != cond or cont["absolvido"] != total - cond:
        raise ValueError("a lista do STF ({}) diverge da página ({} julgados, {} condenações)".format(
            dict(cont), total, cond))
    if any(tira(l["nome"]) not in pagina for l in linhas):
        raise ValueError("há nome na lista do STF que a página não traz")
    return [(l["nome"], l["situacao"]) for l in linhas]


def casa(nome, pessoas):
    """A pessoa já conhecida que é `nome`: grafia igual, ou nome curto em ordem num único nome."""
    k = chaves(nome)
    iguais = [p for p in pessoas if p["chave"] == k]
    if iguais:
        return iguais[0]
    cands = [p for p in pessoas if len(k) >= 2 and (em_ordem(k, p["chave"]) or em_ordem(p["chave"], k))]
    if len(cands) > 1:
        raise ValueError("{!r} casa com mais de uma pessoa: {}".format(nome, [c["nome"] for c in cands]))
    return cands[0] if cands else None


def identifica(nome, lista, pessoas, vinculos):
    p = casa(nome, pessoas)
    if p is None:
        p = {"chave": chaves(nome), "nome": nome, "grafias": {}, "dentro": False}
        pessoas.append(p)
    elif p["chave"] != chaves(nome):
        vinculos.append((lista, nome, p["nome"]))
    if lista in p["grafias"]:
        raise ValueError("a lista {} traz duas grafias de uma pessoa: {!r} e {!r}".format(
            lista, p["grafias"][lista], nome))
    p["grafias"][lista] = nome


def pecas_medidas():
    """(identificador, texto normalizado) das peças medidas: registros PT-63 a PT-80 e páginas da pasta 09 com esses identificadores."""
    pecas = []
    for e in json.loads(LEDGER.read_text(encoding="utf-8"))["eventos"]:
        m = re.fullmatch(r"PT-(\d+)", e.get("id", ""))
        if m and 63 <= int(m.group(1)) <= 80:
            pecas.append((e["id"], tira(json.dumps(e, ensure_ascii=False))))
    for p in sorted(PASTA_09.iterdir()):
        if re.search(r"_PT-(6[3-9]|7\d|80)\.(html|md)$", p.name):
            texto = texto_html(p) if p.suffix == ".html" else p.read_bytes().decode("utf-8", "ignore")
            pecas.append((p.name, tira(texto)))
    return pecas


def citado(p, pecas):
    excluidas = set().union(*(FONTES[l] for l in p["grafias"]))
    formas = {" ".join(chaves(g)) for g in p["grafias"].values()} | {" ".join(p["chave"])}
    formas |= {tira(f) for f in FORMAS_DECIDIDAS.get(" ".join(p["chave"]), [])}
    padroes = [re.compile(r"\b" + re.escape(f) + r"\b") for f in formas]
    return any(pat.search(t) for pid, t in pecas if pid not in excluidas for pat in padroes)


def monta():
    """A união das três listas, sem os 61: (pessoas, fora do 6.3, vínculos não idênticos)."""
    pecas = pecas_medidas()
    pessoas, vinculos = [], []
    for nome in denunciados_pgr():
        identifica(nome, "PGR", pessoas, vinculos)
    for nome in indiciados_pf():
        identifica(nome, "PF", pessoas, vinculos)
    for nome, _ in julgados_stf():
        identifica(nome, "STF", pessoas, vinculos)
    for l in pedidos():
        p = casa(l["nome"], pessoas)
        if p is not None:
            p["dentro"] = True
            if p["chave"] != chaves(l["nome"]):
                vinculos.append(("61", l["nome"], p["nome"]))
    nomes = {" ".join(p["chave"]) for p in pessoas}
    for chave, formas in FORMAS_DECIDIDAS.items():
        if chave not in nomes:
            raise ValueError("forma decidida sem pessoa na união: {!r}".format(chave))
        for f in formas:
            if not any(tira(f) in t for _, t in pecas):
                raise ValueError("forma decidida {!r} não aparece em nenhuma peça medida".format(f))
    fora = sorted((p for p in pessoas if not p["dentro"]), key=lambda p: p["chave"])
    for p in fora:
        p["citado"] = citado(p, pecas)
    return pessoas, fora, vinculos


def linha(i, p):
    listas = [l for l in ORDEM if l in p["grafias"]]
    return [str(i), p["nome"], ";".join(listas),
            " | ".join("{}: {}".format(l, p["grafias"][l]) for l in listas),
            ROTULO, "sim" if p["citado"] else "não"]


def conferencia():
    """Para a checagem 12: recalcula a população e compara com a saída gravada.
    Devolve (contagens, divergências)."""
    pessoas, fora, _ = monta()
    recalc = [linha(i, p) for i, p in enumerate(fora, 1)]
    with open(SAIDA, encoding="utf-8", newline="") as f:
        lido = list(csv.reader(f))
    div = [] if lido == [CABECALHO] + recalc else [
        "{} diverge do recálculo: rode python scripts/gerar_populacao_6_3.py".format(SAIDA.name)]
    cont = {"PF": len(indiciados_pf()), "PGR": len(denunciados_pgr()), "STF": len(julgados_stf()),
            "uniao": len(pessoas), "dentro": sum(p["dentro"] for p in pessoas),
            "fora": len(fora), "citados": sum(p["citado"] for p in fora)}
    return cont, div


def main():
    pessoas, fora, vinculos = monta()
    with open(SAIDA, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(CABECALHO)
        w.writerows(linha(i, p) for i, p in enumerate(fora, 1))
    cont, _ = conferencia()
    print("PF {PF}, PGR {PGR}, STF {STF}; pessoas distintas {uniao}; dentro dos 61: {dentro}; "
          "fora do 6.3: {fora}, dos quais {citados} citados em outra peça medida. Gravado: {arq}".format(
              arq=SAIDA.relative_to(RAIZ).as_posix(), **cont))
    for origem, nome, canon in vinculos:
        print("vínculo {}: {} -> {}".format(origem, nome, canon))
    return 0


if __name__ == "__main__":
    sys.exit(main())
