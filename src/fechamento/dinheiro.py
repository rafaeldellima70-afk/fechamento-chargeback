"""
Utilitários de dinheiro: trabalhar em CENTAVOS INTEIROS.

Por quê? Em float, 0.1 + 0.2 != 0.3. Somando milhares de valores, a diferença
aparece no fechamento e o débito deixa de bater com o crédito. Em inteiros
(centavos) a soma é sempre exata.
"""
from decimal import ROUND_HALF_UP, Decimal


def para_centavos(valor) -> int:
    """'1.234,56' | '1234.56' | 1234.56 -> 123456 (arredondamento comercial)."""
    if isinstance(valor, str):
        texto = valor.strip().replace("R$", "").replace(" ", "")
        if "," in texto:                       # formato brasileiro: ponto = milhar, vírgula = decimal
            texto = texto.replace(".", "").replace(",", ".")
        valor = texto
    return int((Decimal(str(valor)) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def para_reais(centavos: int) -> str:
    """123456 -> '1234,56' (formato aceito pelos sistemas contábeis brasileiros)."""
    sinal = "-" if centavos < 0 else ""
    centavos = abs(centavos)
    return f"{sinal}{centavos // 100},{centavos % 100:02d}"
