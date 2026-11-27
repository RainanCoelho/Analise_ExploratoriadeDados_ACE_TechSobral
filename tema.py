"""Tokens visuais e peças comuns do painel.

As cores vêm do DESIGN.md › Foundations. Nenhuma tela usa hex solto:
tudo passa por este módulo (gráficos) ou por `.streamlit/config.toml` (interface).
"""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# ---------------------------------------------------------------------------
# Cores por papel
# ---------------------------------------------------------------------------
TEXTO = "#1b1b19"
TEXTO_SUAVE = "#5f5e59"
FUNDO = "#fcfcfb"
SUPERFICIE = "#ffffff"   # caixa da dica ao passar o mouse
TRANSPARENTE = "rgba(0,0,0,0)"
BORDA = "#dedcd5"
GRADE = "#e1e0d9"
EIXO = "#c3c2b7"

SERIE = "#2a78d6"        # série única dos gráficos
CONTEXTO = "#b4b2a9"     # o que é contexto (sempre com rótulo)

# Cor fixa por tipo de movimentação: a cor segue o tipo, nunca a posição.
CORES_TIPO = {"saida": "#2a78d6", "entrada": "#eb6834", "correcao": "#1baf7a"}
ROTULOS_TIPO = {"saida": "Saída", "entrada": "Entrada", "correcao": "Correção"}

SEQUENCIAL = ["#cde2fb", "#b7d3f6", "#9ec5f4", "#86b6ef", "#6da7ec",
              "#3987e5", "#256abf", "#1c5cab", "#184f95", "#0d366b"]
DIVERGENTE = [[0.0, "#e34948"], [0.5, "#f0efec"], [1.0, "#2a78d6"]]

FONTE = "IBM Plex Sans, sans-serif"
CONFIG_GRAFICO = {"displayModeBar": False}

# ---------------------------------------------------------------------------
# Modelo dos gráficos (Plotly)
# ---------------------------------------------------------------------------
_eixo = dict(
    gridcolor=GRADE, gridwidth=1, zeroline=False, showline=False, ticks="",
    automargin=True, title=dict(font=dict(size=13, color=TEXTO_SUAVE), standoff=12),
    tickfont=dict(size=12, color=TEXTO_SUAVE),
)

MODELO = go.layout.Template(
    layout=dict(
        font=dict(family=FONTE, size=13, color=TEXTO_SUAVE),
        paper_bgcolor=FUNDO,
        plot_bgcolor=FUNDO,
        margin=dict(l=4, r=16, t=8, b=4),
        xaxis=_eixo,
        yaxis=_eixo,
        separators=",.",
        showlegend=False,
        hoverlabel=dict(bgcolor=SUPERFICIE, bordercolor=BORDA,
                        font=dict(family=FONTE, size=13, color=TEXTO)),
        colorway=[SERIE, "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"],
        bargap=0.35,
    )
)


def mostrar(fig: go.Figure, altura: int) -> None:
    """Aplica o modelo e desenha o gráfico com a largura do contêiner."""
    fig.update_layout(template=MODELO, height=altura)
    st.plotly_chart(fig, theme=None, config=CONFIG_GRAFICO, width="stretch")


def altura_barras(n: int) -> int:
    """Altura de um gráfico de barras horizontais: a barra não engorda com poucos itens."""
    return max(100, 34 * n + 48)


# ---------------------------------------------------------------------------
# Números no padrão brasileiro
# ---------------------------------------------------------------------------

def inteiro(valor: float) -> str:
    return f"{valor:,.0f}".replace(",", ".")


def decimal(valor: float, casas: int = 2) -> str:
    return f"{valor:,.{casas}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def reais(valor: float) -> str:
    return "R$ " + decimal(valor, 2)


def porcento(parte: float, todo: float, casas: int = 0) -> str:
    return decimal(100 * parte / todo, casas) + "%" if todo else "—"


def nome_exibicao(serie: pd.Series) -> pd.Series:
    """Nome tratado (minúsculo, sem acento) com a primeira letra maiúscula, só para exibir."""
    return serie.str.capitalize()


# ---------------------------------------------------------------------------
# Gráficos repetidos
# ---------------------------------------------------------------------------

def barras_horizontais(valores: pd.Series, rotulo_valor) -> None:
    """Barras de uma série só. `valores` já vem em ordem crescente (o maior fica no topo).

    A altura acompanha o número de barras, para a barra não engordar quando o filtro deixa poucas.
    """
    fig = go.Figure(go.Bar(
        x=valores.values, y=list(valores.index), orientation="h",
        marker=dict(color=SERIE, cornerradius=4),
        text=[rotulo_valor(v) for v in valores.values],
        textposition="outside", cliponaxis=False,
        textfont=dict(size=12, color=TEXTO),
        hovertemplate="<b>%{y}</b><br>%{text}<extra></extra>",
    ))
    menor, maior = min(0, valores.min()), max(0, valores.max())
    folga = (maior - menor) * 0.25 or 1
    fig.update_xaxes(visible=False, range=[menor - (folga if menor < 0 else 0), maior + folga])
    fig.update_yaxes(showgrid=False, tickfont=dict(size=13, color=TEXTO))
    mostrar(fig, altura_barras(len(valores)))


def matriz_correlacao(df: pd.DataFrame, rotulos: dict[str, str]) -> pd.DataFrame | None:
    """Correlação de Pearson com rótulos legíveis, ou None se não houver dados para calcular."""
    if len(df) < 3:
        return None
    c = df[list(rotulos)].corr()
    if c.isna().any().any():
        return None
    return c.rename(index=rotulos, columns=rotulos)


def par_mais_forte(c: pd.DataFrame) -> tuple[str, str, float]:
    """O par de colunas diferentes com a maior correlação em valor absoluto."""
    pares = [(a, b, c.loc[a, b]) for i, a in enumerate(c.index) for b in c.columns[i + 1:]]
    return max(pares, key=lambda p: abs(p[2]))


def mostrar_correlacao(c: pd.DataFrame, altura: int = 300) -> None:
    fig = go.Figure(go.Heatmap(
        z=c.values, x=list(c.columns), y=list(c.index),
        zmin=-1, zmax=1, colorscale=DIVERGENTE, showscale=False,
        texttemplate="%{z:.2f}", textfont=dict(family=FONTE, size=15),
        xgap=2, ygap=2,
        hovertemplate="%{y} × %{x}<br>Correlação: %{z:.2f}<extra></extra>",
    ))
    fig.update_xaxes(showgrid=False, side="top", tickfont=dict(size=13, color=TEXTO))
    fig.update_yaxes(showgrid=False, autorange="reversed", tickfont=dict(size=13, color=TEXTO))
    mostrar(fig, altura)


def tabela(df: pd.DataFrame, dinheiro: tuple[str, ...] = (), altura: int = 420) -> None:
    """Tabela com reais e vazios no padrão do painel; a ordenação continua numérica."""
    formatos = {c: (lambda v: reais(v) if pd.notna(v) else "—") for c in dinheiro}
    st.dataframe(
        df.style.format(formatos, na_rep="—"),
        hide_index=True, height=min(altura, 35 * (len(df) + 1) + 3), width="stretch", placeholder="—",
    )


def contagem(n: int, singular: str, plural: str) -> str:
    """'1 produto', '138 produtos'."""
    return f"{inteiro(n)} {singular if n == 1 else plural}"


EIXO_REAIS = ",.2~f"   # 30 · 30,5 · 31: sem casas sobrando e sem repetir rótulo em faixas curtas


# ---------------------------------------------------------------------------
# Peças repetidas
# ---------------------------------------------------------------------------

def titulo_grafico(titulo: str, nota: str | None = None) -> None:
    """Título que diz a conclusão + nota opcional sobre o que entra no gráfico."""
    st.subheader(titulo, anchor=False)
    if nota:
        st.caption(nota)


def vazio(mensagem: str, ao_limpar, nota: str | None = None) -> None:
    """Estado vazio padrão do painel: o que aconteceu + como sair dele."""
    with st.container(border=True):
        st.markdown(f"**{mensagem}**")
        if nota:
            st.caption(nota)
        st.button("Limpar filtros", on_click=ao_limpar)
