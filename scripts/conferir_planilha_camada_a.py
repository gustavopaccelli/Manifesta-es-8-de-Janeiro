"""Confere a planilha da camada A contra o ledger, sem rede.

`data/processed/camada_a_acesso.csv` sai de `localizar_camada_a.py`, e esse gerador NÃO é passo
do ciclo. Por isso o ciclo passou verde com o arquivo atrasado: três obras lidas em 07/12/2026
seguiam PENDENTE nele, e nenhum passo comparava o arquivo com o ledger.

Esta guarda refaz a planilha pelo cálculo do próprio gerador (`montar_planilha` e `serializar`,
os mesmos que `main()` usa) e compara os BYTES com o arquivo em disco. Reprova, não avisa.
Um DOI sem registro no cache também reprova: o único jeito de obtê-lo é consultar o OpenAlex,
e esta guarda não consulta.
"""
import sys

import localizar_camada_a as loc


def main():
    linhas = loc.carregar()
    if len(linhas) != 43:
        print("FALHA: a camada A tem {} itens, não 43 (o gerador aborta com esta contagem)"
              .format(len(linhas)))
        return 1
    guardado = loc.cache_lido()
    faltam = loc.sem_cache(linhas, guardado)
    if faltam:
        print("FALHA: {} DOI(s) sem registro no cache: {}".format(len(faltam), ", ".join(faltam)))
        print("  Rode `python scripts/localizar_camada_a.py`: ele os consulta no OpenAlex.")
        return 1
    saida, _ = loc.montar_planilha(linhas, guardado)
    esperado = loc.serializar(saida)
    atual = loc.SAIDA.read_bytes() if loc.SAIDA.exists() else b""
    if atual == esperado:
        print("OK — planilha confere com o ledger: {} linhas".format(len(saida)))
        return 0
    antes = atual.decode("utf-8-sig", errors="replace").splitlines()
    depois = esperado.decode("utf-8-sig").splitlines()
    so_antes, so_depois = set(antes) - set(depois), set(depois) - set(antes)
    print("FALHA: {} diverge do ledger".format(loc.SAIDA.relative_to(loc.RAIZ)))
    for l in [x for x in antes if x in so_antes][:10]:
        print("  só na planilha: " + l[:160])
    for l in [x for x in depois if x in so_depois][:10]:
        print("  só no ledger:  " + l[:160])
    if not so_antes and not so_depois:
        print("  as mesmas linhas, em outra ordem ou com outro fim de linha")
    print("  Regenere com: python scripts/localizar_camada_a.py")
    return 1


if __name__ == "__main__":
    sys.exit(main())
