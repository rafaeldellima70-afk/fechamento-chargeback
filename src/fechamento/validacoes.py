"""
Validações automáticas do fechamento.

Cada função lança AssertionError com mensagem clara. A ideia é FALHAR ANTES de
gerar um arquivo contábil errado, e não descobrir o erro um mês depois.
"""
import pandas as pd


def conservacao_total(base: pd.DataFrame, detalhe: pd.DataFrame) -> None:
    entrou, distribuido = int(base["centavos"].sum()), int(detalhe["centavos"].sum())
    assert entrou == distribuido, f"Total não se conserva: entrou {entrou} e foi distribuído {distribuido} (centavos)"


def lancamento_consistente(lanc: pd.DataFrame, cfg: dict) -> None:
    deb = lanc.loc[lanc["tipo"] == "D", "centavos"].sum()
    cred = lanc.loc[lanc["tipo"] == "C", "centavos"].sum()
    assert deb == cred, f"Débito ({deb}) diferente do crédito ({cred})"
    assert len(lanc) == 3 * lanc["doc"].nunique(), "Cada documento deve ter exatamente 3 linhas"
    assert (lanc["centavos"] >= 0).all(), "Há valores negativos no lançamento"
    # Protege contra o clássico "arrastar a célula no Excel" que transforma valores fixos em série
    assert set(lanc["empresa"]) == {cfg["empresa"]}, "Empresa diferente da configurada"
    assert set(lanc.loc[lanc["tipo"] != "CAB", "chave"]) == {cfg["chave_debito"], cfg["chave_credito"]}, "Chave de lançamento inesperada"
    assert set(lanc.loc[lanc["tipo"] == "D", "centro_custo"]) == {cfg["centro_custo"]}, "Centro de custo inesperado"
