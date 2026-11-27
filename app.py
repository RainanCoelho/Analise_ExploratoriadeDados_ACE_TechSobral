"""Painel das bases tratadas da TEC Sobral.

Rodar no computador:
    streamlit run app.py
"""

import streamlit as st

import dados

st.set_page_config(
    page_title="Estoque TEC Sobral",
    page_icon=":material/inventory_2:",
    layout="wide",
)

try:
    if dados.bases_existem():
        dados.carregar()
    else:
        with st.spinner("Gerando as bases tratadas a partir da planilha bruta. Isso só acontece na primeira abertura."):
            dados.carregar()
except FileNotFoundError:
    st.error("Não foi possível encontrar a planilha bruta.", icon=":material/error:")
    st.markdown(
        "O painel precisa de `Base_Simulada_TEC_SOBRAL_bruta.xlsx` na pasta do projeto "
        "para gerar as bases tratadas. Coloque o arquivo lá e recarregue a página."
    )
    st.stop()
except Exception as erro:  # planilha corrompida, aba renomeada, coluna faltando...
    st.error("Não foi possível gerar as bases tratadas.", icon=":material/error:")
    st.markdown(
        "A planilha foi encontrada, mas a pipeline parou com o erro abaixo. "
        "Confira se as abas `produto`, `movimentacao` e `categoria` têm os nomes e as colunas originais. "
        "Para ver o passo que falhou, rode `python pipeline.py`."
    )
    st.code(f"{type(erro).__name__}: {erro}", language=None)
    st.stop()

pagina = st.navigation(
    [
        st.Page("paginas/visao_geral.py", title="Visão geral", default=True),
        st.Page("paginas/tratamento.py", title="Tratamento", url_path="tratamento"),
        st.Page("paginas/produtos.py", title="Produtos", url_path="produtos"),
        st.Page("paginas/movimentacoes.py", title="Movimentações", url_path="movimentacoes"),
    ],
    position="top",
)
pagina.run()
