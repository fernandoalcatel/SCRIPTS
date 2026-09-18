"""Conversao de campos inteiros da planilha, sem truncar fracoes."""

import re


def inteiro_texto(valor, campo="valor"):
    texto = str(valor).strip()
    if not re.fullmatch(r"[0-9]+(?:\.0+)?", texto):
        raise ValueError(f"{campo} deve ser inteiro, recebido: {valor!r}")
    return str(int(texto.split(".")[0]))
