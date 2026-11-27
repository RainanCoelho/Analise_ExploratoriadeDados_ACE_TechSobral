import pandas as pd
import streamlit as st

import dados
import pipeline
import tema
from tema import decimal, inteiro, porcento, reais

bases = dados.carregar()
p, m, rel = bases["produto"], bases["movimentacao"], bases["relatorio"]


def removidas(base: str, etapa: str) -> int:
    e = next(e for e in rel[base]["etapas"] if e["etapa"] == etapa)
    return e["linhas_antes"] - e["linhas_depois"]


gerado = pd.Timestamp(rel["gerado_em"])
st.title("Estoque da TEC Sobral", anchor=False)
st.caption(f"Bases tratadas a partir de {rel['planilha']} em {gerado:%d/%m/%Y}, às {gerado:%Hh%M}.")

# ---------------------------------------------------------------------------
# As duas bases
# ---------------------------------------------------------------------------
st.space("small")
col_p, col_m = st.columns(2, gap="medium")

with col_p, st.container(border=True):
    inicio = rel["produto"]["etapas"][0]["linhas_antes"]
    st.metric("Produtos no cadastro tratado", inteiro(len(p)))
    st.caption(
        f"Eram {inteiro(inicio)} na planilha: saíram {removidas('produto', pipeline.ETAPA_DUPLICATAS)} "
        f"linhas duplicadas e {removidas('produto', pipeline.ETAPA_EXTREMOS)} produtos com valores extremos."
    )
    st.page_link("paginas/produtos.py", label="Ver produtos", icon=":material/arrow_forward:")

with col_m, st.container(border=True):
    inicio = rel["movimentacao"]["etapas"][0]["linhas_antes"]
    st.metric("Movimentações na base tratada", inteiro(len(m)))
    st.caption(
        f"Eram {inteiro(inicio)} na planilha: saíram {removidas('movimentacao', pipeline.ETAPA_DUPLICATAS)} "
        f"linhas duplicadas e {inteiro(removidas('movimentacao', pipeline.ETAPA_EXTREMOS))} com valores extremos."
    )
    st.page_link("paginas/movimentacoes.py", label="Ver movimentações", icon=":material/arrow_forward:")

# ---------------------------------------------------------------------------
# O que os dados mostram
# ---------------------------------------------------------------------------
st.space("medium")
st.header("O que os dados mostram", anchor=False)

saidas = int((m["tipo"] == "saida").sum())
por_produto = m.groupby("nome_produto")["quantidade"].sum()
r_precos = p["preco_compra"].corr(p["preco_venda"])
por_categoria = p.groupby("categoria")["valor_total_estoque"].sum()
categoria_top = por_categoria.idxmax()

produto_top = tema.nome_exibicao(pd.Series([por_produto.idxmax()]))[0]

c1, c2, c3, c4 = st.columns(4, gap="medium")
with c1:
    st.metric("Saídas no total de movimentações", porcento(saidas, len(m)))
    st.caption(f"{inteiro(saidas)} de {inteiro(len(m))} registros.")
with c2:
    st.metric("Unidades do produto mais movimentado", inteiro(por_produto.max()))
    st.caption(f"{produto_top}.")
with c3:
    st.metric("Correlação compra × venda", decimal(r_precos))
with c4:
    st.metric("Maior valor por categoria", reais(por_categoria.max()))
    st.caption(f"{categoria_top}, {porcento(por_categoria.max(), por_categoria.sum())} do total.")

# ---------------------------------------------------------------------------
# Pontos de atenção
# ---------------------------------------------------------------------------
st.space("medium")
st.header("Ainda sem tratamento", anchor=False)

formatos_data = m["data_hora"].astype(str).str.replace(r"\d", "9", regex=True).nunique()
minimo_texto = p["estoque_minimo"].isin(["sem", "-"]).sum()
fora_do_cadastro = (m["id_produto"].notna() & ~m["id_produto"].isin(p["id_produto"])).sum()

st.markdown(
    f"""
- **Data e hora das movimentações** continuam como texto, em {formatos_data} formatos (`2025-10-01 08:08:36`, `01/10/2025 08:26` e só a data).
- **{inteiro((m['saldo_apos'] < 0).sum())} movimentações** terminam com saldo negativo.
- **{inteiro(m['preco_unitario'].isna().sum())} movimentações** estão sem preço unitário e **{inteiro(m['id_produto'].isna().sum())}** sem o ID do produto.
- **{inteiro(fora_do_cadastro)} movimentações** são de produtos que saíram do cadastro como valores extremos.
- **Estoque mínimo** continua como texto em {minimo_texto} produtos, com valores como "sem" e "-".
- **Cor e tamanho** ainda têm formas equivalentes separadas, como "preto" e "preta" ou "g" e "grande".
"""
)
