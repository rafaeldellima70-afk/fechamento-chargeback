"""
Gera dados FICTÍCIOS para o fechamento de chargeback.

- conciliador.csv    : chargebacks recebidos pelo conciliador de vendas
- sub_adquirente.csv : relatório próprio da sub-adquirente (tem disputas que o conciliador não recebeu)
- pedidos.csv        : pedidos de cada pagamento, com status e valor líquido (já descontados estornos)
- clientes_erp.csv   : código do cliente no ERP por pedido (alguns ausentes)
"""
import random
from pathlib import Path

import pandas as pd

SEMENTE = 2026
PASTA = Path(__file__).resolve().parent.parent / "data"
STATUS = [90, 90, 90, 30, 20, 95, 98, 70, 42]


def main() -> None:
    rng = random.Random(SEMENTE)
    conc, sub, ped, cli = [], [], [], []
    for i in range(1, 121):
        pay = f"{8000000 + i}"
        qtd_pedidos = rng.choices([1, 2, 3], weights=[75, 20, 5])[0]
        total = 0.0
        for j in range(qtd_pedidos):
            pedido = f"{50000000 + i * 10 + j}"
            liquido = round(rng.uniform(40, 600), 2)
            if rng.random() < 0.05:
                liquido = 0.0                                  # pedido estornado ao cliente
            ped.append({"payment_id": pay, "pedido_id": pedido, "status": rng.choice(STATUS), "liquido": f"{liquido:.2f}"})
            if rng.random() > 0.05:
                cli.append({"pedido_id": pedido, "cliente": f"{3000000 + i * 10 + j}"})
            total += liquido or 50.0
        registro = {"chargeback_id": f"CBK{i:05d}", "payment_id": pay, "valor": f"{total:.2f}".replace(".", ","),
                    "data_venda": f"2026-0{rng.randint(5, 9)}-{rng.randint(10, 28)}", "data_chargeback": f"2026-10-{rng.randint(10, 31)}",
                    "adquirente": rng.choice(["Adquirente A", "Adquirente B"])}
        if i > 110:                      # os últimos só aparecem na sub-adquirente
            sub.append(registro)
        else:
            conc.append(registro)
            if rng.random() < 0.2:
                sub.append(registro)     # também aparece na sub-adquirente (não deve duplicar)

    PASTA.mkdir(exist_ok=True)
    for nome, dados in [("conciliador", conc), ("sub_adquirente", sub), ("pedidos", ped), ("clientes_erp", cli)]:
        pd.DataFrame(dados).to_csv(PASTA / f"{nome}.csv", index=False)
    print(f"{len(conc)} chargebacks no conciliador, {len(sub)} na sub-adquirente, {len(ped)} pedidos")


if __name__ == "__main__":
    main()
