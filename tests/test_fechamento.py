import pytest

from fechamento.dinheiro import para_centavos, para_reais
from fechamento.rateio import ratear


@pytest.mark.parametrize("entrada,esperado", [
    ("1.234,56", 123456), ("1234.56", 123456), (1234.56, 123456),
    ("R$ 10,005", 1001),           # arredondamento comercial (meio para cima)
    ("0,1", 10),
])
def test_para_centavos(entrada, esperado):
    assert para_centavos(entrada) == esperado


def test_para_reais():
    assert para_reais(123456) == "1234,56"
    assert para_reais(5) == "0,05"


def test_rateio_conserva_o_total_mesmo_com_dizima():
    # R$ 100,00 dividido em 3 partes iguais: 33,33 + 33,33 + 33,34
    parcelas, _ = ratear(10000, [("A", 90, 1000), ("B", 90, 1000), ("C", 90, 1000)])
    assert sum(p.centavos for p in parcelas) == 10000
    assert sorted(p.centavos for p in parcelas) == [3333, 3333, 3334]


def test_rateio_proporcional():
    parcelas, _ = ratear(9000, [("A", 90, 2000), ("B", 95, 1000)])
    assert {p.pedido_id: p.centavos for p in parcelas} == {"A": 6000, "B": 3000}


def test_pedido_estornado_fica_fora_do_rateio():
    parcelas, alerta = ratear(5000, [("A", 90, 3000), ("B", 95, 0)])
    assert [p.pedido_id for p in parcelas] == ["A"]
    assert alerta == ""


def test_todos_estornados_gera_alerta_para_contestacao():
    parcelas, alerta = ratear(5000, [("A", 95, 0), ("B", 95, 0)])
    assert alerta == "ESTORNADO_E_CONTESTADO"
    assert sum(p.centavos for p in parcelas) == 5000


def test_pagamento_sem_pedido_falha():
    with pytest.raises(ValueError):
        ratear(100, [])
