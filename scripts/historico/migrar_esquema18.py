#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Migração do codebook para o esquema de 18 campos: entra `grade_funcional`.

Rodada única, executada em 10/12/2026, por decisão do pesquisador: "Faça isso e
elabore esse campo", resposta ao item 73 da ordem de ataque (a grade funcional
do enquadramento como 18º campo). A função de cada registro já vinha sendo
emitida pelo gerador `scripts/gerar_grade_enquadramento.py` desde 21/10/2026,
como inferência declarada. Esta migração a COPIA para o ledger sem alterar
nenhum valor: o dicionário G do gerador é lido por `ast`, sem execução, e cada
função vira o valor do campo.

O VOCABULÁRIO, e cada valor significa coisa distinta de todos os outros:
  D, P, M, C  -- diagnóstico, prognóstico, motivacional, contraquadro; e as
                 combinações na ordem D·P·M·C (DP, DPM...) quando o mesmo campo
                 carrega mais de uma tarefa
  N           -- não é quadro de ação coletiva
  ∅           -- ausência MEDIDA na literatura lida (PT-01)
  —           -- campo vazio: o registro não declara enquadramento
                 (framing_narrativa vazio)

O QUE ESTA MIGRAÇÃO NÃO FAZ. Ela não recodifica nada, não toca ator nem
observação (ficam no gerador) e não cria folha por valor: a função é juízo
analítico declarado, e o campo `framing_narrativa` é a base de cada uma.

Uso:  python scripts/historico/migrar_esquema18.py [--dry-run]
"""

import ast
import json
import sys
from collections import Counter, OrderedDict
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent.parent
JSON_P = RAIZ / "process_tracing_8jan_eventos.json"
GERADOR = RAIZ / "scripts" / "gerar_grade_enquadramento.py"

CAMPO = "grade_funcional"
DEPOIS_DE = "autonomia_movimento"

VOCABULARIO = OrderedDict([
    ("D", "diagnóstico: problematização mais atribuição de culpa ou responsabilidade "
          "(Snow, Vliegenthart e Ketelaars, 2019, p. 396)"),
    ("P", "prognóstico: a solução proposta (p. 396-397)"),
    ("M", "motivacional: a razão para agir, o call to arms (p. 397)"),
    ("C", "contraquadro ou disputa de quadro (p. 395 e 403-404)"),
    ("N", "não é quadro de ação coletiva: avaliação interna de órgão, relato de "
          "inteligência, contrição reputacional"),
    ("∅", "ausência MEDIDA na literatura lida: nenhum quadro unificou o ciclo (PT-01)"),
    ("—", "campo vazio: o registro não declara enquadramento (framing_narrativa vazio)"),
    ("combinações", "dois ou mais de D, P, M, C na ordem D·P·M·C (ex.: DP, DPM)"),
])
VAZIO_FRAMING = {"", "—", "-"}

REVISAO = (
    "2026-12-10 (esquema 18 campos — entra grade_funcional) — por decisão do "
    "pesquisador, em resposta ao item 73 da ordem de ataque: \"Faça isso e elabore "
    "esse campo\". O esquema passa de 17 para 18 campos. `grade_funcional` copia para "
    "o ledger a grade que o gerador emitia desde 21/10/2026 "
    "(docs/referencial/02_GRADE-FUNCIONAL-ENQUADRAMENTO.md), sem alterar nenhum valor: "
    "a migração lê o dicionário G de scripts/gerar_grade_enquadramento.py por ast, sem "
    "executá-lo. Vocabulário: D, P, M, C e as combinações na ordem D·P·M·C; N (não é "
    "quadro de ação coletiva); ∅ (ausência medida, PT-01); — (campo vazio, sem "
    "enquadramento declarado). A partir daqui o gerador lê a função deste campo; ator "
    "e observação continuam no dicionário dele. É juízo analítico declarado, não "
    "codificação de fonte: não há folha por valor, e a base de cada um é o campo "
    "framing_narrativa, como está escrito no documento 02."
)


def funcao_para_valor(funcao):
    """A função do gerador (\"0\", \"N\", \"\" ou letras) vira o valor do campo."""
    if funcao == "0":
        return "—"
    if funcao == "N":
        return "N"
    if funcao == "":
        return "∅"
    assert all(c in "DPMC" for c in funcao), funcao
    assert funcao == "".join(c for c in "DPMC" if c in funcao), \
        "combinação fora da ordem D·P·M·C: " + funcao
    return funcao


def grade_do_gerador():
    """O dicionário G, lido por ast: nada do gerador é executado."""
    arvore = ast.parse(GERADOR.read_text(encoding="utf-8"))
    for no in arvore.body:
        if isinstance(no, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id == "G" for t in no.targets):
            return ast.literal_eval(no.value)
    raise AssertionError("dicionário G não encontrado em " + str(GERADOR))


def main():
    dry = "--dry-run" in sys.argv
    raw = JSON_P.read_bytes().decode("utf-8")
    dados = json.loads(raw)
    assert json.dumps(dados, ensure_ascii=False, indent=2) + "\n" == raw, \
        "o JSON não faz ida e volta idêntica: a migração não grava"
    eventos = dados["eventos"]

    if CAMPO in eventos[0]:
        print("JÁ MIGRADO — o campo {} existe no primeiro registro.".format(CAMPO))
        return 0

    G = grade_do_gerador()
    ids = [ev["id"] for ev in eventos]
    assert sorted(ids) == sorted(G), "ids do ledger e da grade não batem"

    valores = {i: funcao_para_valor(G[i][1]) for i in ids}
    for ev in eventos:
        campo = (ev.get("framing_narrativa") or "").strip()
        assert (valores[ev["id"]] == "—") == (campo in VAZIO_FRAMING), \
            "{}: valor {!r} e framing {!r} não casam".format(
                ev["id"], valores[ev["id"]], campo[:40])

    novos = []
    for ev in eventos:
        assert CAMPO not in ev, ev["id"]
        novo = OrderedDict()
        for k, v in ev.items():
            novo[k] = v
            if k == DEPOIS_DE:
                novo[CAMPO] = valores[ev["id"]]
        assert CAMPO in novo, "{} não tem {}".format(ev["id"], DEPOIS_DE)
        novos.append(novo)

    campos = list(novos[0].keys())
    dados["eventos"] = novos
    dados["metadados"]["colunas_codebook"] = campos
    dados["metadados"]["vocabulario_grade_funcional"] = dict(VOCABULARIO)
    dados["metadados"]["revisoes"].append(REVISAO)

    if dry:
        print("DRY RUN — nada foi escrito\n")
    else:
        JSON_P.write_bytes(
            (json.dumps(dados, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))

    print("{} eventos x {} campos".format(len(novos), len(campos)))
    print("ordem: ... {} -> {} -> {} ...".format(
        DEPOIS_DE, CAMPO, campos[campos.index(CAMPO) + 1]))
    contagem = Counter(valores.values())
    print("\n{}".format(CAMPO.upper()))
    for valor, n in sorted(contagem.items(), key=lambda kv: (-kv[1], kv[0])):
        print("  {:3d}  {}".format(n, valor))
    return 0


if __name__ == "__main__":
    sys.exit(main())
