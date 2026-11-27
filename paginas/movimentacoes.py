import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import dados
import tema
from tema import decimal, inteiro, porcento

bases = dados.carregar()
mov = bases["movimentacao"]

TIPOS = list(tema.ROTULOS_TIPO)
FILTROS = {"mov_tipos": TIPOS, "mov_categorias": [], "mov_busca": ""}
for chave, padrao in FILTROS.items():
    st.session_state.setdefault(chave, list(padrao) if isinstance(padrao, list) else padrao)


def limpar_filtros() -> None:
    for chave, padrao in FILTROS.items():
        st.session_state[chave] = list(padrao) if isinstance(padrao, list) else padrao


st.title("Movimentações", anchor=False)

col_tipo, col_cat, col_busca, _ = st.columns([2, 2, 2, 1], gap="small", vertical_alignment="bottom")
with col_tipo:
    tipos = st.pills(
        "Tipo", TIPOS, selection_mode="multi", key="mov_tipos", format_func=tema.ROTULOS_TIPO.get
    )
with col_cat:
    categorias = st.multiselect(
        "Categoria", bases["categorias"], key="mov_categorias", placeholder="Todas as categorias"
    )
with col_busca:
    busca = st.text_input("Produto", key="mov_busca", placeholder="Buscar pelo nome")

f = mov[mov["tipo"].isin(tipos)]
if categorias:
    f = f[f["categoria"].isin(categorias)]
if busca.strip():
    f = f[f["nome_produto"].str.contains(dados.normalizar_busca(busca), regex=False)]

if f.empty:
    tema.vazio("Nenhuma movimentação com esses filtros.", limpar_filtros)
    st.stop()

# ---------------------------------------------------------------------------
# Números principais
# ---------------------------------------------------------------------------
soma_tipo = f.groupby("tipo")["quantidade"].sum()
correcao = int(soma_tipo.get("correcao", 0))
k1, k2, k3, k4 = st.columns(4, gap="medium")
k1.metric("Movimentações", inteiro(len(f)))
k2.metric("Unidades que saíram", inteiro(soma_tipo.get("saida", 0)))
k3.metric("Unidades que entraram", inteiro(soma_tipo.get("entrada", 0)))
k4.metric(
    "Saldo das correções", ("+" if correcao > 0 else "−" if correcao < 0 else "") + inteiro(abs(correcao)),
    help="Soma das correções: as positivas aumentam o estoque, as negativas (avaria, perda, furto) diminuem.",
)

st.space("small")

# ---------------------------------------------------------------------------
# Produtos mais movimentados e quantidade por tipo
# ---------------------------------------------------------------------------
top = f.groupby("nome_produto")["quantidade"].sum().nlargest(10).sort_values()
top.index = tema.nome_exibicao(pd.Series(top.index))
altura_linha1 = max(320, tema.altura_barras(len(top)))
col_a, col_b = st.columns(2, gap="medium")

with col_a, st.container(border=True):
    tema.titulo_grafico(
        f"{top.index[-1]} lidera: {inteiro(top.iloc[-1])} unidades",
        "10 produtos com mais unidades, somando os tipos selecionados.",
    )
    tema.barras_horizontais(top, inteiro)

with col_b, st.container(border=True):
    presentes = [t for t in TIPOS if t in soma_tipo.index]
    if {"saida", "entrada"} <= set(presentes) and soma_tipo["entrada"] > 0:
        titulo = f"Saídas: {decimal(soma_tipo['saida'] / soma_tipo['entrada'], 1)}× as entradas"
    else:
        titulo = "Unidades por tipo"
    tema.titulo_grafico(titulo, "Correções negativas descontam das positivas.")
    fig = go.Figure(go.Bar(
        x=[tema.ROTULOS_TIPO[t] for t in presentes], y=[soma_tipo[t] for t in presentes],
        marker=dict(color=[tema.CORES_TIPO[t] for t in presentes], cornerradius=4),
        text=[inteiro(soma_tipo[t]) for t in presentes], textposition="outside", cliponaxis=False,
        textfont=dict(size=13, color=tema.TEXTO),
        hovertemplate="<b>%{x}</b><br>%{text} unidades<extra></extra>",
    ))
    menor, maior = min(0, soma_tipo.min()), max(0, soma_tipo.max())
    fig.update_yaxes(tickformat=",d", range=[menor * 1.2, maior * 1.15 or 1])
    # As três posições ficam fixas: tirar um tipo no filtro não alarga as outras barras.
    fig.update_xaxes(
        showgrid=False, tickfont=dict(size=13, color=tema.TEXTO),
        categoryorder="array", categoryarray=list(tema.ROTULOS_TIPO.values()), range=[-0.5, 2.5],
    )
    tema.mostrar(fig, altura_linha1)

# ---------------------------------------------------------------------------
# Quantidade × saldo e correlação
# ---------------------------------------------------------------------------
col_c, col_d = st.columns(2, gap="medium")

with col_c, st.container(border=True):
    ate3 = (f["quantidade"].abs() <= 3).sum()
    tema.titulo_grafico(f"{porcento(ate3, len(f))} movimentam até 3 unidades")
    contagem = f.groupby(["saldo_apos", "quantidade"]).size().unstack(fill_value=0)
    contagem = contagem.reindex(
        index=range(int(f["saldo_apos"].min()), int(f["saldo_apos"].max()) + 1),
        columns=range(int(f["quantidade"].min()), int(f["quantidade"].max()) + 1),
        fill_value=0,
    )
    escala = [[i / (len(tema.SEQUENCIAL) - 1), cor] for i, cor in enumerate(tema.SEQUENCIAL)]
    fig = go.Figure(go.Heatmap(
        z=contagem.replace(0, np.nan).values, x=list(contagem.columns), y=list(contagem.index),
        colorscale=escala, xgap=1, ygap=1,
        colorbar=dict(title=dict(text="Movimentações", side="top", font=dict(size=12)),
                      thickness=10, outlinewidth=0, tickformat=",d", tickfont=dict(size=12)),
        hovertemplate="Quantidade: %{x}<br>Saldo após: %{y}<br>%{z:,d} movimentações<extra></extra>",
    ))
    fig.update_xaxes(title_text="Quantidade movimentada", showgrid=False)
    fig.update_yaxes(title_text="Saldo após a movimentação", showgrid=False)
    tema.mostrar(fig, 360)

with col_d, st.container(border=True):
    rotulos = {"quantidade": "Quantidade", "preco_unitario": "Preço unitário", "saldo_apos": "Saldo após"}
    matriz = tema.matriz_correlacao(f, rotulos)
    sem_preco = int(f["preco_unitario"].isna().sum())
    nota = None
    if sem_preco:
        nota = f"{inteiro(sem_preco)} movimentações sem preço ficam fora das relações com o preço."
    if matriz is None:
        tema.titulo_grafico("Correlação entre quantidade, preço e saldo")
        st.info("A correlação precisa de pelo menos 3 movimentações com valores diferentes. Amplie os filtros para ver.")
    else:
        _, _, valor = tema.par_mais_forte(matriz)
        forca = "fraca" if abs(valor) < 0.4 else "moderada" if abs(valor) < 0.7 else "forte"
        tema.titulo_grafico(f"Correlação mais forte: {decimal(valor)}, {forca}", nota)
        tema.mostrar_correlacao(matriz, 360)

# ---------------------------------------------------------------------------
# Tabela
# ---------------------------------------------------------------------------
st.space("small")
st.header("Movimentações tratadas", anchor=False)
st.caption(
    f"{tema.contagem(len(f), 'registro', 'registros')}. A data e a hora estão como vieram da planilha, "
    "porque os notebooks não as converteram."
)
vista = f.assign(
    tipo=f["tipo"].map(tema.ROTULOS_TIPO),
    id_produto=f["id_produto"].astype("Int64"),
)[[
    "id_movimentacao", "data_hora", "tipo", "nome_produto", "categoria", "quantidade",
    "preco_unitario", "saldo_apos", "justificativa", "id_produto", "id_usuario",
]].rename(columns={
    "id_movimentacao": "ID", "data_hora": "Data e hora", "tipo": "Tipo", "nome_produto": "Produto",
    "categoria": "Categoria", "quantidade": "Quantidade", "preco_unitario": "Preço unitário",
    "saldo_apos": "Saldo após", "justificativa": "Justificativa", "id_produto": "ID do produto",
    "id_usuario": "Usuário",
})
tema.tabela(vista, dinheiro=("Preço unitário",))
