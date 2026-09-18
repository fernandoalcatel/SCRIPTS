from validacao_erbs import filtrar_erbs_validas
import pandas as pd
from pathlib import Path

# === CONFIG ===
pasta_script = Path(__file__).parent

arquivo_origem = Path(r"C:\SCRIPTS\RFP_MASTER.xlsx")
arquivo_destino = Path(r"C:\python\RELATION_4G_4G\4G_4G.xlsx")

# === 1. COPIAR ABA 4G ===
df_4g = pd.read_excel(arquivo_origem, sheet_name="4G")
df_4g = filtrar_erbs_validas(df_4g)

with pd.ExcelWriter(arquivo_destino, engine="openpyxl") as writer:
    df_4g.to_excel(writer, index=False, sheet_name="4G")

# === 2. DEFINIR ARQUIVO DE TRABALHO ===
arquivo_excel = arquivo_destino

# === LEITURA ===
df = pd.read_excel(arquivo_excel)
df = filtrar_erbs_validas(df)
df.columns = df.columns.str.strip()

df = df[["[P]SIGLA_ERB_UF", "[P]SIGLA_LOGICA", "[P]DL_EARFCN"]].dropna()

arquivos_gerados = []

# === PROCESSAMENTO ===
for erb, grupo in df.groupby("[P]SIGLA_ERB_UF"):

    linhas = []

    # 🔹 HEADER
    linhas += [
        "lt all",
        "confb+",
        "confd+",
        ""
    ]

    cells = grupo.drop_duplicates(subset=["[P]SIGLA_LOGICA"])

    # 🔹 1. Frequências únicas
    freqs = sorted(cells["[P]DL_EARFCN"].unique())

    for freq in freqs:
        linhas += [
            "cr ENodeBFunction=1,EUtraNetwork=1",
            f"crn ENodeBFunction=1,EUtraNetwork=1,EUtranFrequency=LTE_{int(freq)}",
            f"arfcnValueEUtranDl {int(freq)}",
            "end",
            ""
        ]

    # 🔹 2. EUtranFreqRelation por célula
    for _, row in cells.iterrows():

        cell = row["[P]SIGLA_LOGICA"]

        for freq in freqs:
            linhas += [
                f"crn ENodeBFunction=1,EUtranCellFDD={cell},EUtranFreqRelation=LTE_{int(freq)}",
                f"eutranFrequencyRef ENodeBFunction=1,EUtraNetwork=1,EUtranFrequency=LTE_{int(freq)}",
                "cellReselectionPriority 4",
                "end",
                ""
            ]

    # 🔥 3. EUtranCellRelation
    for _, origem in cells.iterrows():

        cell_origem = origem["[P]SIGLA_LOGICA"]

        for freq in freqs:

            vizinhas_freq = cells[cells["[P]DL_EARFCN"] == freq]

            for _, vizinha in vizinhas_freq.iterrows():

                cell_vizinha = vizinha["[P]SIGLA_LOGICA"]

                if cell_origem == cell_vizinha:
                    continue

                linhas += [
                    f"crn ENodeBFunction=1,EUtranCellFDD={cell_origem},EUtranFreqRelation=LTE_{int(freq)},EUtranCellRelation={cell_vizinha}",
                    f"neighborCellRef ENodeBFunction=1,EUtranCellFDD={cell_vizinha}",
                    "sCellCandidate 2",
                    "loadBalancing 2",
                    "end",
                    ""
                ]

    # 🔹 CRIAR PASTA DESTINO (C:\SCRIPTS\<ERB>\RELATION)
    pasta_destino = Path(r"C:\SCRIPTS") / erb / "RELATION"
    pasta_destino.mkdir(parents=True, exist_ok=True)

    # 🔹 SALVAR ARQUIVO NA PASTA CORRETA
    caminho_saida = pasta_destino / f"{erb}.mos"

    with open(caminho_saida, "w", encoding="utf-8") as f:
        f.write("\n".join(linhas))

    arquivos_gerados.append(str(caminho_saida))

# === OUTPUT ===
print("\nArquivos gerados:")
for arquivo in arquivos_gerados:
    print(arquivo)
