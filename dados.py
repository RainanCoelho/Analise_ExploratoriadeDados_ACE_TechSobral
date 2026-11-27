"""Carga das bases tratadas para o painel.

Se os arquivos de `dados_tratados/` não existirem (primeira abertura na nuvem,
por exemplo), roda a pipeline antes de ler.
"""

from __future__ import annotations

import json
import unicodedata

import pandas as pd
import streamlit as st

import pipeline


ARQUIVOS = [pipeline.ARQUIVO_PRODUTO, pipeline.ARQUIVO_MOVIMENTACAO,
            pipeline.ARQUIVO_CATEGORIA, pipeline.ARQUIVO_RELATORIO]


def bases_existem() -> bool:
    return all((pipeline.PASTA_SAIDA / n).exists() for n in ARQUIVOS)


def carregar() -> dict:
    """Lê as bases tratadas, gerando-as antes se ainda não existirem.

    O cache é refeito sozinho quando a pipeline roda de novo, porque a data dos arquivos muda.
    """
    if not bases_existem():
        pipeline.executar()
    versao = max((pipeline.PASTA_SAIDA / n).stat().st_mtime for n in ARQUIVOS)
    return _ler(versao)


@st.cache_data(show_spinner=False, max_entries=1)
def _ler(versao: float) -> dict:
    """Lê os arquivos e acrescenta colunas só de exibição (a base não muda)."""
    pasta = pipeline.PASTA_SAIDA
    produto = pd.read_csv(pasta / pipeline.ARQUIVO_PRODUTO)
    movimentacao = pd.read_csv(pasta / pipeline.ARQUIVO_MOVIMENTACAO)
    categoria = pd.read_csv(pasta / pipeline.ARQUIVO_CATEGORIA)
    relatorio = json.loads((pasta / pipeline.ARQUIVO_RELATORIO).read_text(encoding="utf-8"))

    nomes_categoria = dict(zip(categoria["id_categoria"], categoria["nome"]))
    produto["categoria"] = produto["id_categoria"].map(nomes_categoria)
    # O milhar do código é a categoria (4014 → 4), inclusive nas linhas sem id_produto.
    movimentacao["categoria"] = (movimentacao["codigo_produto"] // 1000).map(nomes_categoria)

    return {
        "produto": produto,
        "movimentacao": movimentacao,
        "categorias": list(categoria["nome"]),
        "relatorio": relatorio,
    }


def normalizar_busca(texto: str) -> str:
    """Deixa a busca no mesmo padrão dos nomes tratados: minúscula e sem acento."""
    return unicodedata.normalize("NFKD", texto.strip().lower()).encode("ascii", "ignore").decode()


def arquivo(nome: str) -> bytes:
    """Bytes de um arquivo de `dados_tratados/`, para os botões de download."""
    return (pipeline.PASTA_SAIDA / nome).read_bytes()
