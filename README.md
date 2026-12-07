# Fechamento Mensal de Chargeback

Pipeline em Python para o fechamento contábil mensal de chargebacks: concilia duas fontes, rateia cada chargeback entre os pedidos do pagamento, separa **perda** de **reclassificação** e gera o **lançamento contábil em massa** com validações automáticas.

> **Dados, contas contábeis e códigos 100% fictícios.** Versão de portfólio inspirada em um processo real de tesouraria. Nenhum dado, plano de contas ou layout proprietário foi utilizado.

## O problema

Todo mês, a área financeira precisa reconhecer no resultado a perda com chargebacks. O processo manual tem várias armadilhas:

- o **conciliador** de vendas não recebe todas as disputas, e uma sub-adquirente tem um relatório próprio;
- **um pagamento pode cobrir vários pedidos**, cada um com status diferente (um entregue, que é perda, e outro devolvido, que é reclassificação);
- nem todo pedido é encontrado no **ERP**;
- o lançamento contábil é montado em planilha, e **arrastar uma célula no Excel** transforma valores fixos em sequência (empresa 1000, 1001, 1002...).

## O que o pipeline faz

1. **Complementa** o conciliador com as disputas que só a sub-adquirente reportou (casamento por valor + data da venda + data do chargeback).
2. **Rateia** cada chargeback entre os pedidos do pagamento, proporcionalmente ao valor líquido:
   - tudo em **centavos inteiros**, e a soma das parcelas sempre fecha com o total;
   - o centavo de arredondamento vai para a maior parcela;
   - pedidos com líquido zero ficam de fora. Se **todos** foram estornados, o caso é sinalizado como `ESTORNADO_E_CONTESTADO`: o dinheiro saiu duas vezes, então é preciso contestar.
3. **Classifica** cada parcela como `PERDA` ou `RECLASSIFICA` conforme o status do pedido (regras em `config/regras.json`).
4. **Gera o lançamento em massa:** 1 documento por pedido, com 3 linhas (cabeçalho, débito e crédito), valores fixos e positivos.
5. **Valida antes de gravar** e para tudo com uma mensagem clara se alguma regra falhar:
   - total que entrou = total distribuído;
   - débito = crédito;
   - exatamente 3 linhas por documento;
   - nenhum valor negativo;
   - empresa, chaves e centro de custo iguais aos configurados (protege contra o "arrastar no Excel").

## Saídas (`output/AAAA-MM/`)

| Arquivo | Conteúdo |
|---|---|
| `pedido_a_pedido.csv` | Uma linha por chargeback × pedido, com valor rateado e classe |
| `lancamento_em_massa.csv` | Arquivo para importação no ERP (`;`, vírgula decimal, cp1252) |
| `complemento_sub_adquirente.csv` | Disputas que o conciliador não recebeu |
| `contestar_estornados.csv` | Casos em que o cliente foi reembolsado **e** contestou |

## Como rodar

```bash
pip install -r requirements.txt
python src/gerar_dados.py
python src/fechar_mes.py --mes 2026-10
pytest
```

## Decisões técnicas

- **Centavos inteiros** em vez de float: soma exata, débito sempre igual ao crédito.
- **Regras de negócio em arquivo de configuração**, não no código.
- **Validações como "contrato":** é melhor o processo falhar do que gerar um arquivo contábil errado.
- **IDs lidos como texto:** IDs longos não viram notação científica.
- **Testes** para a conversão de valores e para o rateio (dízimas, proporção, estornos).

## Tecnologias

Python · pandas · pytest
