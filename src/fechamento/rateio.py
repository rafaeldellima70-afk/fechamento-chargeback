"""
Rateio do valor de um chargeback entre os pedidos de um mesmo pagamento.

Um pagamento pode cobrir vários pedidos, cada um com um status diferente
(um entregue, outro cancelado). Para saber quanto do chargeback é perda e
quanto é reclassificação, o valor é dividido proporcionalmente ao valor
líquido de cada pedido (já descontados estornos).

Garantia principal: a soma das parcelas é SEMPRE igual ao valor original.
A diferença de arredondamento (o "centavo perdido") vai para a maior parcela.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Parcela:
    pedido_id: str
    status: int
    centavos: int


def ratear(valor_centavos: int, pedidos: list[tuple[str, int, int]]) -> tuple[list[Parcela], str]:
    """
    pedidos: lista de (pedido_id, status, liquido_centavos).
    Retorna (parcelas, alerta). O alerta não vazio indica um caso para análise.
    """
    if not pedidos:
        raise ValueError("Pagamento sem pedidos: não há como ratear")

    positivos = [p for p in pedidos if p[2] > 0]
    alerta = ""
    if not positivos:
        # Todos os pedidos já foram estornados ao cliente e mesmo assim houve chargeback:
        # o dinheiro saiu duas vezes. Rateia em partes iguais e sinaliza para contestação.
        positivos = [(pid, st, 1) for pid, st, _ in pedidos]
        alerta = "ESTORNADO_E_CONTESTADO"

    base = sum(p[2] for p in positivos)
    parcelas = [valor_centavos * liq // base for _, _, liq in positivos]   # divisão inteira: nunca passa do total
    sobra = valor_centavos - sum(parcelas)
    parcelas[max(range(len(parcelas)), key=parcelas.__getitem__)] += sobra

    return [Parcela(pid, st, c) for (pid, st, _), c in zip(positivos, parcelas)], alerta
