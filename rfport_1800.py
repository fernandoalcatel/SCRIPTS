"""C-1800 acompanha as portas RF da V-1800 correspondente no mesmo site."""
import pandas as pd


def herdar_rfport_c1800(df):
    resultado = df.copy()
    nome = resultado['[P]SIGLA_LOGICA'].astype('string').str.strip().str.upper()
    banda = resultado['[P]BANDA_OPERACAO'].astype('string').str.upper()
    eh_1800 = banda.str.contains(r'(?<!\d)1800(?!\d)', regex=True, na=False)
    for idx in resultado.index[eh_1800 & nome.str.startswith('C', na=False)]:
        row = resultado.loc[idx]
        site = row['[P]SIGLA_ERB_UF']
        candidatas = resultado.loc[
            eh_1800 & nome.str.startswith('V', na=False)
            & resultado['[P]SIGLA_ERB_UF'].eq(site)
        ]
        # Cxxx e Vxxx sao o par preferencial; setores logicos podem se repetir.
        par = candidatas.loc[nome.loc[candidatas.index].eq('V' + nome.loc[idx][1:])]
        if par.empty:
            par = candidatas.loc[candidatas['[SECTOR_EQUIP]'].eq(row['[SECTOR_EQUIP]'])]
        if len(par) != 1:
            raise ValueError(f"{site}/{nome.loc[idx]}: esperado um par V-1800 para copiar RFPORT; encontrados {len(par)}")
        portas = par.iloc[0]['[RFPORT]']
        if pd.isna(portas) or not str(portas).strip():
            raise ValueError(f"{site}/{nome.loc[idx]}: RFPORT da V-1800 correspondente esta vazio")
        resultado.at[idx, '[RFPORT]'] = portas
    return resultado
