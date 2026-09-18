from validacao_erbs import filtrar_erbs_validas
import pandas as pd
import os
import sys

# ==============================
# CONFIG
# ==============================
ARQUIVO_EXCEL = r"C:\SCRIPTS\RFP_MASTER.xlsx"
ABA = "4G"
BASE_PATH = r"C:\SCRIPTS"
RADIO_PREFIX = "AIR" if "--digital" in sys.argv else "RRU"

# ==============================
# NORMALIZAR COLUNAS
# ==============================
def normalizar_colunas(df):
    df.columns = (
        df.columns
        .str.strip()
        .str.replace("[", "", regex=False)
        .str.replace("]", "", regex=False)
    )
    return df

# ==============================
# VALIDAR COLUNAS
# ==============================
def validar_colunas(df):
    colunas_necessarias = [
        "PSIGLA_ERB_UF",
        "RRU_POSITION",
        "RIPORT",
        "RILINK_1_CASCATA",
        "CASCATA_1_ORIGEM_(DATA2)",
        "RILINK_2_CASCATA",
        "CASCATA_2_ORIGEM_(DATA2)"
    ]

    faltando = [c for c in colunas_necessarias if c not in df.columns]

    if faltando:
        print("\n❌ ERRO: Colunas não encontradas:")
        for c in faltando:
            print(f" - {c}")
        sys.exit(1)

# ==============================
# TEMPLATE
# ==============================
def gerar_rilink_principal(rru_position, riport):
    return f"""/////// Rilink {rru_position} ///////
cr Equipment=1,RiLink={rru_position}
FieldReplaceableUnit=1,RiPort={riport} #riPortRef1
FieldReplaceableUnit={RADIO_PREFIX}-{rru_position},RiPort=DATA_1 #riPortRef2
lset Equipment=1,RiLink={rru_position}$ fronthaulDeviceLineRate 0
lset Equipment=1,RiLink={rru_position}$ transportType 0
"""

def gerar_cascata(rilink_cascata, origem):
    return f"""/////// Rilink {rilink_cascata} ///////
cr Equipment=1,RiLink={rilink_cascata}
FieldReplaceableUnit={RADIO_PREFIX}-{origem},RiPort=DATA_2 #riPortRef1
FieldReplaceableUnit={RADIO_PREFIX}-{rilink_cascata},RiPort=DATA_1 #riPortRef2
lset Equipment=1,RiLink={rilink_cascata}$ fronthaulDeviceLineRate 0
lset Equipment=1,RiLink={rilink_cascata}$ transportType 0
"""

# ==============================
# LEITURA
# ==============================
try:
    df = pd.read_excel(ARQUIVO_EXCEL, sheet_name=ABA)
    df = filtrar_erbs_validas(df)
except Exception as e:
    print(f"\n❌ Erro ao ler Excel: {e}")
    sys.exit(1)

df = normalizar_colunas(df)
validar_colunas(df)

# ==============================
# PROCESSAMENTO
# ==============================
for site, grupo in df.groupby("PSIGLA_ERB_UF"):

    conteudo_final = ""
    rru_processados = set()  # 🔥 CONTROLE DE DUPLICIDADE

    for _, row in grupo.iterrows():

        try:
            rru_position = int(row["RRU_POSITION"])
            riport = str(row["RIPORT"]).strip()

            rilink_1 = row["RILINK_1_CASCATA"]
            origem_1 = row["CASCATA_1_ORIGEM_(DATA2)"]

            rilink_2 = row["RILINK_2_CASCATA"]
            origem_2 = row["CASCATA_2_ORIGEM_(DATA2)"]

        except Exception:
            continue

        # ==============================
        # EVITAR DUPLICIDADE RRU
        # ==============================
        if rru_position in rru_processados:
            continue

        rru_processados.add(rru_position)

        # ==============================
        # RILINK PRINCIPAL
        # ==============================
        conteudo_final += gerar_rilink_principal(rru_position, riport) + "\n"

        # ==============================
        # CASCATA 1
        # ==============================
        if pd.notna(rilink_1) and pd.notna(origem_1):
            conteudo_final += gerar_cascata(int(rilink_1), int(origem_1)) + "\n"

        # ==============================
        # CASCATA 2
        # ==============================
        if pd.notna(rilink_2) and pd.notna(origem_2):
            conteudo_final += gerar_cascata(int(rilink_2), int(origem_2)) + "\n"

    # ==============================
    # SALVAR
    # ==============================
    pasta_site = os.path.join(BASE_PATH, site)

    if not os.path.exists(pasta_site):
        print(f"⚠️ Pasta não encontrada: {pasta_site}")
        continue

    nome_arquivo = f"08_RILINK_{site}.mos"
    caminho_arquivo = os.path.join(pasta_site, nome_arquivo)

    with open(caminho_arquivo, "w", encoding="utf-8") as f:
        f.write(conteudo_final.strip())

    print(f"✅ {nome_arquivo}")

print("\n🚀 Finalizado.")
