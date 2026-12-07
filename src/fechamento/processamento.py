"""
Etapas do fechamento mensal de chargeback.

1. complementar  : inclui disputas que a sub-adquirente reportou e o conciliador não recebeu
2. explodir      : rateia cada chargeback por pedido e classifica perda x reclassificação
3. lancamentos   : gera o lançamento contábil em massa (3 linhas por pedido)
"""
import pandas as pd

from .dinheiro import para_reais
from .rateio import ratear


def complementar(conciliador: pd.DataFrame, sub_adquirente: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Casa os relatórios por (valor, data da venda, data do chargeback); o que sobrar entra como complemento."""
    chave = ["centavos", "data_venda", "data_chargeback"]
    casado = sub_adquirente.merge(conciliador[chave].drop_duplicates(), on=chave, how="left", indicator=True)
    faltantes = casado[casado["_merge"] == "left_only"].drop(columns="_merge")
    complemento = faltantes.assign(adquirente="Sub-adquirente", origem="complemento")
    base = pd.concat([conciliador.assign(origem="conciliador"), complemento], ignore_index=True)
    return base, faltantes


def explodir(base: pd.DataFrame, pedidos: pd.DataFrame, clientes: pd.DataFrame, reclassifica: dict) -> pd.DataFrame:
    """Uma linha por (chargeback, pedido), com valor rateado, classificação e cliente."""
    linhas = []
    for cbk in base.itertuples():
        do_pagamento = pedidos[pedidos["payment_id"] == cbk.payment_id]
        if do_pagamento.empty:
            linhas.append({"chargeback_id": cbk.chargeback_id, "payment_id": cbk.payment_id, "pedido_id": None,
                           "status": None, "centavos": cbk.centavos, "classe": "SEM_PEDIDO", "alerta": "pagamento sem pedido"})
            continue
        parcelas, alerta = ratear(int(cbk.centavos), list(do_pagamento[["pedido_id", "status", "liquido_centavos"]].itertuples(index=False, name=None)))
        for p in parcelas:
            linhas.append({"chargeback_id": cbk.chargeback_id, "payment_id": cbk.payment_id, "pedido_id": p.pedido_id,
                           "status": p.status, "centavos": p.centavos,
                           "classe": "RECLASSIFICA" if str(p.status) in reclassifica else "PERDA", "alerta": alerta})
    df = pd.DataFrame(linhas).merge(clientes, on="pedido_id", how="left")
    df.loc[df["cliente"].isna() & df["pedido_id"].notna(), "classe"] = "CLIENTE_NAO_ENCONTRADO"
    return df


def lancamentos(detalhe: pd.DataFrame, cfg: dict, data_lancamento: str) -> pd.DataFrame:
    """
    Um documento por pedido (parcelas do mesmo pedido são somadas), 3 linhas cada:
    cabeçalho, débito (conta de perda) e crédito (cliente). Valores SEMPRE positivos e fixos.
    Pedidos sem cliente ficam de fora (não há contra quem creditar) e vão para relatório próprio.
    """
    validos = detalhe[detalhe["cliente"].notna()]
    por_pedido = validos.groupby(["pedido_id", "cliente"], as_index=False)["centavos"].sum()
    linhas = []
    for n, r in enumerate(por_pedido.itertuples(), start=1):
        texto = f"{cfg['texto']} PED. {r.pedido_id} CLI. {r.cliente}"
        valor = para_reais(int(r.centavos))
        linhas += [
            {"doc": n, "linha": 0, "tipo": "CAB", "empresa": cfg["empresa"], "chave": "", "conta": "", "valor": "",
             "centavos": 0, "data": data_lancamento, "centro_custo": "", "texto": r.pedido_id},
            {"doc": n, "linha": 1, "tipo": "D", "empresa": cfg["empresa"], "chave": cfg["chave_debito"], "conta": cfg["conta_debito"],
             "valor": valor, "centavos": int(r.centavos), "data": data_lancamento, "centro_custo": cfg["centro_custo"], "texto": texto},
            {"doc": n, "linha": 2, "tipo": "C", "empresa": cfg["empresa"], "chave": cfg["chave_credito"], "conta": str(r.cliente),
             "valor": valor, "centavos": int(r.centavos), "data": data_lancamento, "centro_custo": "", "texto": texto},
        ]
    return pd.DataFrame(linhas)
