"""Pipeline de tratamento das abas `produto` e `movimentacao`.

Repete, na mesma ordem, os passos dos notebooks
`DocumentoACE_Produto_documentado.ipynb` e
`DocumentoACE_Movimentacao_documentado.ipynb`, só que lendo a planilha
local e salvando o resultado em `dados_tratados/`.

Uso:
    python pipeline.py
    python pipeline.py --planilha caminho/da/planilha.xlsx --saida outra_pasta
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent
PASTA_SAIDA = RAIZ / "dados_tratados"

ARQUIVO_PRODUTO = "produto_tratado.csv"
ARQUIVO_MOVIMENTACAO = "movimentacao_tratada.csv"
ARQUIVO_CATEGORIA = "categoria.csv"
ARQUIVO_EXCEL = "Base_TEC_SOBRAL_tratada.xlsx"
ARQUIVO_RELATORIO = "relatorio_pipeline.json"

LIMITE_ZSCORE = 3
ETAPA_DUPLICATAS = "Remoção de duplicatas"
ETAPA_EXTREMOS = "Remoção de valores extremos"
NUMERICAS_PRODUTO = ["quantidade_atual", "preco_compra", "preco_venda"]
NUMERICAS_MOVIMENTACAO = ["quantidade", "preco_unitario", "saldo_apos"]


# ---------------------------------------------------------------------------
# Funções usadas pelas duas abas
# ---------------------------------------------------------------------------

def achar_planilha(pasta: Path = RAIZ) -> Path:
    """Acha a planilha bruta na pasta do projeto (o nome pode ter ' (1)')."""
    candidatas = sorted(pasta.glob("Base_Simulada_TEC_SOBRAL_bruta*.xlsx"))
    if not candidatas:
        raise FileNotFoundError(
            f"Nenhuma planilha 'Base_Simulada_TEC_SOBRAL_bruta*.xlsx' em {pasta}"
        )
    return candidatas[0]


def milhar(n: int) -> str:
    """Inteiro com ponto de milhar: 20.349."""
    return f"{int(n):,}".replace(",", ".")


def brl(valor: float) -> str:
    """Formata em reais no padrão brasileiro: R$ 12.376,94."""
    return "R$ " + f"{valor:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")


def padronizar_texto(serie: pd.Series) -> pd.Series:
    """Tira espaços nas pontas, passa para minúsculas e remove os acentos."""
    return (
        serie.str.strip()
        .str.lower()
        .str.normalize("NFKD")
        .str.encode("ascii", errors="ignore")
        .str.decode("utf-8")
    )


def zscore(dados: pd.DataFrame) -> pd.DataFrame:
    """Quantos desvios-padrão cada valor está da média da sua coluna."""
    return (dados - dados.mean()) / dados.std()


def normalizar_min_max(dados: pd.DataFrame) -> pd.DataFrame:
    """Leva cada coluna para o intervalo de -1 a 1."""
    return 2 * (dados - dados.min()) / (dados.max() - dados.min()) - 1


def marcar_outliers(df: pd.DataFrame, colunas: list[str]) -> pd.Series:
    """Linhas com |z| acima do limite em pelo menos uma das colunas.

    Valores nulos não são marcados, porque NaN > 3 dá False.
    """
    return (zscore(df[colunas]).abs() > LIMITE_ZSCORE).any(axis=1)


class Registro:
    """Guarda, para cada etapa, quantas linhas entraram e saíram."""

    def __init__(self) -> None:
        self.etapas: list[dict] = []

    def anotar(self, etapa: str, antes: int, depois: int, detalhe: str, **extra) -> None:
        self.etapas.append(
            {"etapa": etapa, "linhas_antes": antes, "linhas_depois": depois, "detalhe": detalhe, **extra}
        )


# ---------------------------------------------------------------------------
# Aba produto
# ---------------------------------------------------------------------------

def tratar_produto(bruto: pd.DataFrame) -> tuple[pd.DataFrame, list[dict]]:
    df = bruto.copy()
    reg = Registro()
    n = len(df)
    reg.anotar("Leitura", n, n, f"{milhar(n)} registros e {df.shape[1]} colunas na aba produto.")

    # 1. Padronização dos textos
    distintos = []
    for col in ["nome", "cor", "tamanho"]:
        antes = df[col].nunique()
        df[col] = padronizar_texto(df[col])
        distintos.append(f"{col}: {antes} → {df[col].nunique()}")
    reg.anotar(
        "Padronização dos textos", n, n,
        "Valores distintos em " + "; ".join(distintos) + ".",
    )

    # 2. Conversão dos preços ("R$ 30,49" → 30.49)
    com_rs = []
    for col in ["preco_compra", "preco_venda"]:
        com_rs.append(f"{col}: {int(df[col].astype(str).str.contains('R$', regex=False).sum())}")
        df[col] = (
            df[col].astype(str)
            .str.replace("R$", "", regex=False)
            .str.replace(",", ".")
            .str.strip()
            .astype(float)
        )
    reg.anotar(
        "Conversão dos preços", n, n,
        "Valores no formato 'R$ 30,49' convertidos para número em " + "; ".join(com_rs) + ".",
    )

    # 3. Remoção de duplicatas
    duplicadas = int(df.duplicated().sum())
    df = df.drop_duplicates()
    reg.anotar(ETAPA_DUPLICATAS, n, len(df), f"{milhar(duplicadas)} linhas idênticas removidas.")
    n = len(df)

    # 4. Verificação de nulos (só conta, não altera)
    reg.anotar(
        "Verificação de nulos", n, n,
        f"Mantidos {int(df['cor'].isna().sum())} nulos em cor e "
        f"{int(df['tamanho'].isna().sum())} em tamanho: o atributo não se aplica a todo produto.",
    )

    # 5. Remoção de outliers (|z| > 3)
    outliers = marcar_outliers(df, NUMERICAS_PRODUTO)
    removidos = sorted(df.loc[outliers, "nome"].tolist())
    df = df[~outliers].reset_index(drop=True)
    reg.anotar(
        ETAPA_EXTREMOS, n, len(df),
        f"{len(removidos)} produtos com |z| > {LIMITE_ZSCORE} em "
        f"{', '.join(NUMERICAS_PRODUTO)}: {', '.join(removidos)}.",
        removidos=removidos,
    )
    n = len(df)

    # 6. Coluna derivada (criada no notebook junto com o gráfico por categoria)
    df["valor_total_estoque"] = df["quantidade_atual"] * df["preco_venda"]
    reg.anotar(
        "Valor em estoque", n, n,
        "Nova coluna valor_total_estoque = quantidade_atual × preco_venda "
        f"(total {brl(df['valor_total_estoque'].sum())}).",
    )

    return df, reg.etapas


# ---------------------------------------------------------------------------
# Aba movimentacao
# ---------------------------------------------------------------------------

def tratar_movimentacao(bruto: pd.DataFrame) -> tuple[pd.DataFrame, list[dict]]:
    df = bruto.copy()
    reg = Registro()
    n = len(df)
    reg.anotar("Leitura", n, n, f"{milhar(n)} registros e {df.shape[1]} colunas na aba movimentacao.")

    # 1. Padronização dos textos
    distintos = []
    for col in ["tipo", "nome_produto"]:
        antes = df[col].nunique()
        df[col] = padronizar_texto(df[col])
        distintos.append(f"{col}: {antes} → {df[col].nunique()}")
    reg.anotar(
        "Padronização dos textos", n, n,
        "Valores distintos em " + "; ".join(distintos) + ".",
    )

    # 2. Remoção de duplicatas
    duplicadas = int(df.duplicated().sum())
    df = df.drop_duplicates()
    reg.anotar(ETAPA_DUPLICATAS, n, len(df), f"{milhar(duplicadas)} linhas idênticas removidas.")
    n = len(df)

    # 3. Unificação dos tipos
    df["tipo"] = df["tipo"].replace({"ent": "entrada", "venda": "saida", "ajuste": "correcao"})
    reg.anotar(
        "Unificação dos tipos", n, n,
        "ent → entrada, venda → saida, ajuste → correcao. "
        f"Restam {df['tipo'].nunique()} tipos: {', '.join(sorted(df['tipo'].unique()))}.",
    )

    # 4. Correção do sinal das saídas negativas (correções negativas ficam como estão)
    erro = (df["tipo"] == "saida") & (df["quantidade"] < 0)
    df.loc[erro, "quantidade"] = df.loc[erro, "quantidade"].abs()
    reg.anotar(
        "Correção do sinal", n, n,
        f"{milhar(erro.sum())} saídas com quantidade negativa passaram a positivas.",
    )

    # 5. Conversão do preço unitário ("4,19" → 4.19)
    texto = df["preco_unitario"].astype(str)
    com_virgula = int(texto.str.contains(",", regex=False).sum())
    df["preco_unitario"] = texto.str.replace(",", ".").str.strip().astype(float)
    reg.anotar(
        "Conversão do preço unitário", n, n,
        f"{milhar(com_virgula)} preços com vírgula decimal convertidos; "
        f"{milhar(df['preco_unitario'].isna().sum())} preços ausentes mantidos sem estimativa.",
    )

    # 6. Remoção de outliers (|z| > 3)
    outliers = marcar_outliers(df, NUMERICAS_MOVIMENTACAO)
    por_tipo = df.loc[outliers, "tipo"].value_counts()
    df = df[~outliers].reset_index(drop=True)
    reg.anotar(
        ETAPA_EXTREMOS, n, len(df),
        f"{milhar(outliers.sum())} linhas com |z| > {LIMITE_ZSCORE} em "
        f"{', '.join(NUMERICAS_MOVIMENTACAO)} ("
        + ", ".join(f"{milhar(qtd)} {tipo}" for tipo, qtd in por_tipo.items())
        + ").",
    )

    return df, reg.etapas


# ---------------------------------------------------------------------------
# Execução
# ---------------------------------------------------------------------------

def executar(planilha: Path | None = None, saida: Path = PASTA_SAIDA) -> dict:
    """Lê a planilha bruta, trata as duas abas e salva tudo em `saida`."""
    planilha = Path(planilha) if planilha else achar_planilha()
    saida = Path(saida)
    saida.mkdir(parents=True, exist_ok=True)

    produto, etapas_produto = tratar_produto(pd.read_excel(planilha, sheet_name="produto"))
    movimentacao, etapas_mov = tratar_movimentacao(pd.read_excel(planilha, sheet_name="movimentacao"))
    categoria = pd.read_excel(planilha, sheet_name="categoria")

    # CSV com BOM para os acentos abrirem certo no Excel
    produto.to_csv(saida / ARQUIVO_PRODUTO, index=False, encoding="utf-8-sig")
    movimentacao.to_csv(saida / ARQUIVO_MOVIMENTACAO, index=False, encoding="utf-8-sig")
    categoria.to_csv(saida / ARQUIVO_CATEGORIA, index=False, encoding="utf-8-sig")
    with pd.ExcelWriter(saida / ARQUIVO_EXCEL) as excel:
        produto.to_excel(excel, sheet_name="produto", index=False)
        movimentacao.to_excel(excel, sheet_name="movimentacao", index=False)

    relatorio = {
        "gerado_em": datetime.now().isoformat(timespec="seconds"),
        "planilha": planilha.name,
        "produto": {
            "linhas": len(produto), "colunas": produto.shape[1], "etapas": etapas_produto,
        },
        "movimentacao": {
            "linhas": len(movimentacao), "colunas": movimentacao.shape[1], "etapas": etapas_mov,
        },
    }
    (saida / ARQUIVO_RELATORIO).write_text(
        json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return relatorio


def main() -> None:
    parser = argparse.ArgumentParser(description="Trata as abas produto e movimentacao.")
    parser.add_argument("--planilha", type=Path, help="planilha bruta (padrão: a da pasta do projeto)")
    parser.add_argument("--saida", type=Path, default=PASTA_SAIDA, help="pasta dos arquivos tratados")
    args = parser.parse_args()

    relatorio = executar(args.planilha, args.saida)
    for aba in ["produto", "movimentacao"]:
        print(f"\n== {aba}: {relatorio[aba]['linhas']} linhas, {relatorio[aba]['colunas']} colunas")
        for e in relatorio[aba]["etapas"]:
            print(f"  {e['etapa']:<28} {e['linhas_antes']:>6} → {e['linhas_depois']:<6} {e['detalhe']}")
    print(f"\nArquivos salvos em {Path(args.saida).resolve()}")


if __name__ == "__main__":
    main()
