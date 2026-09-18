from validacao_erbs import filtrar_erbs_validas
from valores_inteiros import inteiro_texto
import pandas as pd
import os

# ==============================
# CONFIG
# ==============================

excel_file = "RFP_MASTER.xlsx"
sheet_name = "5G"
template_file = "04_RN_GNBDU_5G.xml"

# ==============================
# LEITURA
# ==============================

df = pd.read_excel(excel_file, sheet_name=sheet_name)
df = filtrar_erbs_validas(df)

# 🔥 Remove duplicados por ERB
df = df.drop_duplicates(subset=["[P]SIGLA_ERB_UF"])

# Ler template uma única vez
with open(template_file, "r", encoding="utf-8") as f:
    template = f.read()

# ==============================
# PROCESSAMENTO
# ==============================

total = 0
ignorados = 0

for index, row in df.iterrows():

    try:
        # ------------------------------
        # CAMPOS
        # ------------------------------
        sigla = str(row["[P]SIGLA_ERB_UF"]).strip()
        if sigla.lower() in ("", "nan", "nat", "none", "<na>"):
            continue
        gnbid = inteiro_texto(row["[P]GNODEB_ID"], "gNBId")
        mnc   = inteiro_texto(row["[P]MNC"], "MNC")

        if not sigla or sigla.lower() == "nan":
            print(f"[Linha {index}] SIGLA vazia, pulando...")
            continue

        # ------------------------------
        # PASTA
        # ------------------------------
        os.makedirs(sigla, exist_ok=True)

        # ------------------------------
        # NOME DO ARQUIVO
        # ------------------------------
        file_name = f"04_RN_GNBDU_5G_{sigla}.xml"
        file_path = os.path.join(sigla, file_name)

        # ------------------------------
        # EVITAR SOBRESCREVER
        # ------------------------------
        if os.path.exists(file_path):
            print(f"[SKIP] Já existe: {file_path}")
            ignorados += 1
            continue

        # ------------------------------
        # GERAR XML
        # ------------------------------
        xml = template
        xml = xml.replace("MCH31_MA", sigla)
        xml = xml.replace("5381721", gnbid)
        xml = xml.replace("<mnc>11</mnc>", f"<mnc>{mnc}</mnc>")

        # ------------------------------
        # SALVAR
        # ------------------------------
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(xml)

        print(f"[OK] {file_path}")
        total += 1

    except Exception as e:
        print(f"[ERRO] Linha {index}: {e}")

# ==============================
# RESUMO
# ==============================

print("\n==============================")
print(f"Gerados: {total}")
print(f"Ignorados: {ignorados}")
print("==============================")