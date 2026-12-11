"""Confere a planilha da camada A contra o ledger, sem rede.

`data/processed/camada_a_acesso.csv` sai de `localizar_camada_a.py`, e esse gerador NÃO é passo
do ciclo. Por isso o ciclo passou verde com o arquivo atrasado: três obras lidas em 07/12/2026
seguiam PENDENTE nele, e nenhum passo comparava o arquivo com o ledger.

Esta guarda refaz a planilha pelo cálculo do próprio gerador (`montar_planilha` e `serializar`,
os mesmos que `main()` usa) e compara os BYTES com o arquivo em disco. Reprova, não avisa.
Um DOI sem registro no cache também reprova: o único jeito de obtê-lo é consultar o OpenAlex,
e esta guarda não consulta.

O QUE ELA PROVA, E O QUE NÃO PROVA. Prova que a planilha versionada é a que o ledger produz
sobre o corpus DESTE checkout. Não prova que o ledger está certo. O corpus é entrada: a rota
CORPUS depende de o arquivo existir em `Fontes/`, e `Fontes/` está fora do git por licença. Num
clone sem os PDFs a regeneração diverge da versionada (medido em 08/12/2026: 10 linhas de cada
lado, rc=1). Por isso a presença dos arquivos declarados é conferida ANTES da comparação, e a
falta de um deles é reprovada pelo nome, e não como divergência.
"""
import sys

import localizar_camada_a as loc


def main():
    linhas = loc.carregar()
    if len(linhas) != 44:  # 43 -> 44 em 11/12/2026, com a obra de 2016
        print("FALHA: a camada A tem {} itens, não 44 (o gerador aborta com esta contagem)"
              .format(len(linhas)))
        return 1
    guardado = loc.cache_lido()
    faltam = loc.sem_cache(linhas, guardado)
    if faltam:
        print("FALHA: {} DOI(s) sem registro no cache: {}".format(len(faltam), ", ".join(faltam)))
        print("  Rode `python scripts/localizar_camada_a.py`: ele os consulta no OpenAlex.")
        return 1
    # A PRESENÇA VEM ANTES DA COMPARAÇÃO. Um caminho declarado que não existe faz a rota cair
    # de CORPUS para ABERTO, VITRINE ou FECHADO, e a comparação reprova com linhas que não
    # dizem a causa. A causa é uma só: o arquivo não está neste checkout.
    ausentes = sorted(c for c in loc.caminhos_declarados() if not (loc.RAIZ / c).exists())
    if ausentes:
        print("FALHA: {} arquivo(s) declarado(s) na camada A não estão neste checkout"
              .format(len(ausentes)))
        for c in ausentes[:10]:
            print("  ausente: " + c)
        if len(ausentes) > 10:
            print("  ... e mais {}".format(len(ausentes) - 10))
        print("  Fontes/ está fora do git (licença): a planilha só se reproduz com o corpus.")
        print("  Rode esta guarda onde Fontes/ estiver completo.")
        return 1
    saida, _ = loc.montar_planilha(linhas, guardado)
    esperado = loc.serializar(saida)
    atual = loc.SAIDA.read_bytes() if loc.SAIDA.exists() else b""
    if atual == esperado:
        print("OK — planilha confere com o ledger e com o corpus deste checkout: {} linhas"
              .format(len(saida)))
        return 0
    antes = atual.decode("utf-8-sig", errors="replace").splitlines()
    depois = esperado.decode("utf-8-sig").splitlines()
    so_antes, so_depois = set(antes) - set(depois), set(depois) - set(antes)
    print("FALHA: {} diverge do ledger: {} linha(s) só na planilha, {} só no ledger "
          "(mostradas até 10 de cada)".format(loc.SAIDA.relative_to(loc.RAIZ),
                                             len(so_antes), len(so_depois)))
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
