import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import dados
import pipeline
import tema
from tema import inteiro, porcento

bases = dados.carregar()
rel = bases["relatorio"]

st.title("Como os dados foram tratados", anchor=False)
st.caption(
    "A pipeline (`pipeline.py`) repete os notebooks do grupo na mesma ordem e salva o resultado em `dados_tratados/`."
)

ESCALAS = ["Valores originais", "Min-max (−1 a 1)", "Z-score"]


def grafico_linhas(etapas: list[dict], unidade: str) -> None:
    """Cascata: linhas da planilha, o que cada etapa tirou e o que sobrou."""
    inicio, fim = etapas[0]["linhas_antes"], etapas[-1]["linhas_depois"]
    cortes = [e for e in etapas if e["linhas_depois"] < e["linhas_antes"]]
    nomes = ["Planilha bruta"] + [e["etapa"].removeprefix("Remoção de ").capitalize() for e in cortes] + ["Base tratada"]
    valores = [inicio] + [e["linhas_depois"] - e["linhas_antes"] for e in cortes] + [0]
    textos = [inteiro(inicio)] + ["−" + inteiro(e["linhas_antes"] - e["linhas_depois"]) for e in cortes] + [inteiro(fim)]

    tema.titulo_grafico(f"{porcento(fim, inicio, 1)} das {unidade} foram mantidas")
    fig = go.Figure(go.Waterfall(
        x=nomes, y=valores, text=textos,
        measure=["absolute"] + ["relative"] * len(cortes) + ["total"],
        textposition="outside", cliponaxis=False,
        textfont=dict(size=13, color=tema.TEXTO),
        totals=dict(marker=dict(color=tema.SERIE)),
        decreasing=dict(marker=dict(color=tema.CONTEXTO)),
        connector=dict(line=dict(color=tema.EIXO, width=1)),
        hovertemplate="<b>%{x}</b><br>%{text} linhas<extra></extra>",
    ))
    fig.update_layout(waterfallgap=0.55)
    fig.update_yaxes(range=[0, inicio * 1.15], tickformat=",d")
    fig.update_xaxes(showgrid=False, tickfont=dict(size=13, color=tema.TEXTO))
    tema.mostrar(fig, 300)


def tabela_etapas(etapas: list[dict]) -> None:
    linhas = pd.DataFrame({
        "Etapa": [e["etapa"] for e in etapas],
        "Linhas": [
            inteiro(e["linhas_depois"]) if e["linhas_antes"] == e["linhas_depois"]
            else f"{inteiro(e['linhas_antes'])} → {inteiro(e['linhas_depois'])}"
            for e in etapas
        ],
        "O que foi feito": [e["detalhe"] for e in etapas],
    })
    st.table(linhas, hide_index=True, border="horizontal")


def escalas(df: pd.DataFrame, identificacao: list[str], numericas: list[str], chave: str) -> None:
    st.subheader("Normalização e padronização", anchor=False)
    st.caption(
        "Min-max: 2 × (valor − mínimo) / (máximo − mínimo) − 1. "
        "Z-score: (valor − média) / desvio-padrão. A base tratada guarda os valores originais."
    )
    escala = st.segmented_control(
        "Escala", ESCALAS, default=ESCALAS[0], key=chave, required=True, label_visibility="collapsed"
    )
    valores = df[numericas]
    if escala == ESCALAS[1]:
        valores = pipeline.normalizar_min_max(valores)
    elif escala == ESCALAS[2]:
        valores = pipeline.zscore(valores)
    vista = pd.concat([df[identificacao], valores], axis=1)
    casas = 2 if escala == ESCALAS[0] else 3
    st.dataframe(
        vista.style.format(precision=casas, decimal=",", thousands=".", na_rep="—"),
        hide_index=True, height=320, width="stretch", placeholder="—",
    )


aba_produto, aba_movimentacao = st.tabs(["Produtos", "Movimentações"])

with aba_produto:
    etapas = rel["produto"]["etapas"]
    with st.container(border=True):
        grafico_linhas(etapas, "linhas")
    tabela_etapas(etapas)
    escalas(bases["produto"], ["nome"], pipeline.NUMERICAS_PRODUTO, "escala_produto")

with aba_movimentacao:
    etapas = rel["movimentacao"]["etapas"]
    with st.container(border=True):
        grafico_linhas(etapas, "linhas")
    tabela_etapas(etapas)
    escalas(bases["movimentacao"], ["nome_produto", "tipo"], pipeline.NUMERICAS_MOVIMENTACAO, "escala_mov")

st.space("medium")
st.header("Baixar as bases tratadas", anchor=False)
with st.container(horizontal=True, gap="small"):
    st.download_button(
        "Excel com as duas abas", dados.arquivo(pipeline.ARQUIVO_EXCEL),
        file_name=pipeline.ARQUIVO_EXCEL, type="primary", icon=":material/download:",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", on_click="ignore",
    )
    st.download_button(
        "CSV de produtos", dados.arquivo(pipeline.ARQUIVO_PRODUTO),
        file_name=pipeline.ARQUIVO_PRODUTO, mime="text/csv", icon=":material/download:", on_click="ignore",
    )
    st.download_button(
        "CSV de movimentações", dados.arquivo(pipeline.ARQUIVO_MOVIMENTACAO),
        file_name=pipeline.ARQUIVO_MOVIMENTACAO, mime="text/csv", icon=":material/download:", on_click="ignore",
    )
