"""
Executa o fechamento mensal de chargeback com os dados fictícios de data/.

Uso:
    python src/fechar_mes.py --mes 2026-10
"""
import argparse
import calendar
import json
from pathlib import Path

import pandas as pd

from fechamento import processamento, validacoes
from fechamento.dinheiro import para_centavos, para_reais

RAIZ = Path(__file__).resolve().parent.parent


def ler(nome: str) -> pd.DataFrame:
    # Tudo como texto: IDs longos não podem virar número (perdem dígitos em notação científica)
    return pd.read_csv(RAIZ / "data" / nome, dtype=str)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mes", default="2026-10", help="AAAA-MM")
    args = parser.parse_args()
    ano, mes = map(int, args.mes.split("-"))
    data_lanc = f"{calendar.monthrange(ano, mes)[1]:02d}{mes:02d}{ano}"   # último dia do mês, DDMMAAAA

    cfg = json.loads((RAIZ / "config" / "regras.json").read_text(encoding="utf-8"))
    conciliador, sub = ler("conciliador.csv"), ler("sub_adquirente.csv")
    for df in (conciliador, sub):
        df["centavos"] = df["valor"].map(para_centavos)
    pedidos = ler("pedidos.csv")
    pedidos["status"] = pedidos["status"].astype(int)
    pedidos["liquido_centavos"] = pedidos["liquido"].map(para_centavos)
    clientes = ler("clientes_erp.csv")

    base, faltantes = processamento.complementar(conciliador, sub)
    detalhe = processamento.explodir(base, pedidos, clientes, cfg["status_reclassifica"])
    validacoes.conservacao_total(base, detalhe)
    lanc = processamento.lancamentos(detalhe, cfg["lancamento"], data_lanc)
    validacoes.lancamento_consistente(lanc, cfg["lancamento"])

    saida = RAIZ / "output" / args.mes
    saida.mkdir(parents=True, exist_ok=True)
    detalhe.to_csv(saida / "pedido_a_pedido.csv", index=False)
    faltantes.to_csv(saida / "complemento_sub_adquirente.csv", index=False)
    detalhe[detalhe["alerta"] == "ESTORNADO_E_CONTESTADO"].to_csv(saida / "contestar_estornados.csv", index=False)
    lanc.drop(columns="centavos").to_csv(saida / "lancamento_em_massa.csv", index=False, sep=";", encoding="cp1252")

    resumo = detalhe.groupby("classe")["centavos"].sum()
    print(f"Fechamento {args.mes}: {len(base)} chargebacks ({len(faltantes)} complementados da sub-adquirente)")
    for classe, c in resumo.items():
        print(f"  {classe:<24} R$ {para_reais(int(c)):>12}")
    print(f"  {'TOTAL':<24} R$ {para_reais(int(detalhe['centavos'].sum())):>12}")
    print(f"Lançamento: {lanc['doc'].nunique()} documentos, débito = crédito ✔")
    print(f"Arquivos em {saida}")


if __name__ == "__main__":
    main()
