import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import dados
import pipeline
import tema
from tema import decimal, inteiro, reais

bases = dados.carregar()
produto = bases["produto"]

FILTROS = {"prod_categorias": [], "prod_busca": ""}
for chave, padrao in FILTROS.items():
    st.session_state.setdefault(chave, padrao)


def limpar_filtros() -> None:
    for chave, padrao in FILTROS.items():
        st.session_state[chave] = padrao


st.title("Produtos", anchor=False)

col_cat, col_busca, _ = st.columns([2, 2, 3], gap="small")
with col_cat:
    categorias = st.multiselect(
        "Categoria", bases["categorias"], key="prod_categorias", placeholder="Todas as categorias"
    )
with col_busca:
    busca = st.text_input("Produto", key="prod_busca", placeholder="Buscar pelo nome")

f = produto
if categorias:
    f = f[f["categoria"].isin(categorias)]
if busca.strip():
    f = f[f["nome"].str.contains(dados.normalizar_busca(busca), regex=False)]

if f.empty:
    termo = dados.normalizar_busca(busca)
    saiu = next(e for e in bases["relatorio"]["produto"]["etapas"] if e["etapa"] == pipeline.ETAPA_EXTREMOS)
    nota = None
    if termo and any(termo in nome for nome in saiu.get("removidos", [])):
        nota = "Esse produto existe na planilha, mas saiu do cadastro tratado como valor extremo. A etapa está na página Tratamento."
    tema.vazio("Nenhum produto com esses filtros.", limpar_filtros, nota)
    st.stop()

f = f.assign(nome_exibido=tema.nome_exibicao(f["nome"]))

# ---------------------------------------------------------------------------
# Números principais
# ---------------------------------------------------------------------------
k1, k2, k3, k4 = st.columns(4, gap="medium")
k1.metric("Produtos", inteiro(len(f)))
k2.metric("Unidades em estoque", inteiro(f["quantidade_atual"].sum()))
k3.metric("Valor em estoque", reais(f["valor_total_estoque"].sum()), help="Quantidade atual × preço de venda.")
k4.metric("Sem estoque", inteiro((f["quantidade_atual"] == 0).sum()))

st.space("small")

# ---------------------------------------------------------------------------
# Valor por categoria e custo × venda
# ---------------------------------------------------------------------------
por_categoria = f.groupby("categoria")["valor_total_estoque"].sum().sort_values()
altura_linha1 = max(320, tema.altura_barras(len(por_categoria)))
col_a, col_b = st.columns(2, gap="medium")

with col_a, st.container(border=True):
    if len(por_categoria) > 1:
        titulo = f"Maior valor: {por_categoria.idxmax()}"
    else:
        titulo = f"{por_categoria.idxmax()}: {reais(por_categoria.iloc[0])} em estoque"
    tema.titulo_grafico(titulo, "Valor em estoque (quantidade × preço de venda) por categoria.")
    tema.barras_horizontais(por_categoria, reais)

with col_b, st.container(border=True):
    r = f["preco_compra"].corr(f["preco_venda"]) if len(f) >= 3 else float("nan")
    if pd.notna(r) and r >= 0.7:
        titulo = f"Venda acompanha a compra ({decimal(r)})"
    elif pd.notna(r):
        titulo = f"Compra × venda ({decimal(r)})"
    else:
        titulo = "Compra × venda"
    tema.titulo_grafico(titulo)
    fig = go.Figure(go.Scatter(
        x=f["preco_compra"], y=f["preco_venda"], mode="markers",
        marker=dict(size=9, color=tema.SERIE, opacity=0.8, line=dict(color=tema.FUNDO, width=1)),
        customdata=f["nome_exibido"],
        hovertemplate="<b>%{customdata}</b><br>Compra: R$ %{x:,.2f}<br>Venda: R$ %{y:,.2f}<extra></extra>",
    ))
    fig.update_xaxes(title_text="Preço de compra (R$)", tickformat=tema.EIXO_REAIS)
    fig.update_yaxes(title_text="Preço de venda (R$)", tickformat=tema.EIXO_REAIS)
    tema.mostrar(fig, altura_linha1)

# ---------------------------------------------------------------------------
# Distribuição do preço e correlação
# ---------------------------------------------------------------------------
col_c, col_d = st.columns(2, gap="medium")

with col_c, st.container(border=True):
    q1, q3 = f["preco_venda"].quantile([0.25, 0.75])
    if len(f) >= 4:
        titulo = f"Metade custa de {reais(q1)} a {reais(q3)}"
    else:
        titulo = "Preço de venda"
    tema.titulo_grafico(titulo)
    fig = go.Figure(go.Box(
        x=f["preco_venda"], orientation="h", name="",
        boxpoints="all", jitter=0.6, pointpos=0, hoveron="points",
        marker=dict(color=tema.SERIE, size=7, opacity=0.5),
        line=dict(color=tema.TEXTO_SUAVE, width=1.5), fillcolor=tema.TRANSPARENTE,
        customdata=f["nome_exibido"],
        hovertemplate="<b>%{customdata}</b><br>Venda: R$ %{x:,.2f}<extra></extra>",
    ))
    fig.update_xaxes(title_text="Preço de venda (R$)", tickformat=tema.EIXO_REAIS)
    fig.update_yaxes(showticklabels=False, showgrid=False)
    tema.mostrar(fig, 300)

with col_d, st.container(border=True):
    rotulos = {"quantidade_atual": "Estoque", "preco_compra": "Preço de compra", "preco_venda": "Preço de venda"}
    matriz = tema.matriz_correlacao(f, rotulos)
    if matriz is None:
        tema.titulo_grafico("Correlação entre estoque e preços")
        st.info("A correlação precisa de pelo menos 3 produtos com valores diferentes. Amplie os filtros para ver.")
    else:
        _, _, valor = tema.par_mais_forte(matriz)
        tema.titulo_grafico(f"Correlação mais forte: {decimal(valor)}")
        tema.mostrar_correlacao(matriz, 300)

# ---------------------------------------------------------------------------
# Tabela
# ---------------------------------------------------------------------------
st.space("small")
st.header("Cadastro tratado", anchor=False)
st.caption(
    f"{tema.contagem(len(f), 'produto', 'produtos')}. Nome, cor e tamanho aparecem como ficaram "
    "na base tratada: minúsculos e sem acento."
)
vista = f[[
    "codigo", "nome", "categoria", "cor", "tamanho", "quantidade_atual",
    "preco_compra", "preco_venda", "valor_total_estoque", "estoque_minimo",
]].rename(columns={
    "codigo": "Código", "nome": "Produto", "categoria": "Categoria", "cor": "Cor", "tamanho": "Tamanho",
    "quantidade_atual": "Em estoque", "preco_compra": "Preço de compra", "preco_venda": "Preço de venda",
    "valor_total_estoque": "Valor em estoque", "estoque_minimo": "Estoque mínimo",
})
tema.tabela(vista, dinheiro=("Preço de compra", "Preço de venda", "Valor em estoque"))
