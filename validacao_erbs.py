"""Descarta registros sem ERB antes de agrupar ou gerar arquivos."""

import pandas as pd


def filtrar_erbs_validas(df):
    nomes = {"[P]SIGLA_ERB_UF", "PSIGLA_ERB_UF", "SIGLA_ERB_UF"}
    coluna = next((c for c in df.columns if str(c).strip().upper() in nomes), None)
    if coluna is None:
        return df  # O gerador continua responsavel por validar o cabecalho.
    valores = df[coluna]
    textos = valores.astype("string").str.strip()
    ausentes = {"", "nat", "nan", "none", "null", "<na>"}
    validos = valores.notna() & ~textos.str.lower().isin(ausentes)
    resultado = df.loc[validos].copy()
    resultado[coluna] = textos.loc[validos]
    return resultado
