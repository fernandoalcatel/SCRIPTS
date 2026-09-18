from validacao_erbs import filtrar_erbs_validas
from valores_inteiros import inteiro_texto
import pandas as pd
import os

# ==============================
# CONFIG
# ==============================

excel_path = "RFP_MASTER.xlsx"
sheet_name = "5G"
template_path = "04_RN_GNBCUCP_SA_5G.xml"

# ==============================
# LEITURA
# ==============================

df = pd.read_excel(excel_path, sheet_name=sheet_name)
df = filtrar_erbs_validas(df)

# 🔥 REMOVE DUPLICADOS AQUI
df = df.drop_duplicates(subset=["[P]SIGLA_ERB_UF"])

# Ler template
with open(template_path, "r", encoding="utf-8") as f:
    template_xml = f.read()

base_name = os.path.basename(template_path).replace(".xml", "")

# ==============================
# PROCESSAMENTO
# ==============================

total = 0

for index, row in df.iterrows():

    try:
        sigla = str(row["[P]SIGLA_ERB_UF"]).strip()
        if sigla.lower() in ("", "nan", "nat", "none", "<na>"):
            continue
        gnbid = inteiro_texto(row["[P]GNODEB_ID"], "gNBId")
        mnc = inteiro_texto(row["[P]MNC"], "MNC")

        if not sigla or sigla.lower() == "nan":
            continue

        # Pasta
        os.makedirs(sigla, exist_ok=True)

        # Nome
        file_name = f"{base_name}_{sigla}.xml"
        full_path = os.path.join(sigla, file_name)

        # Se já existe, pula
        if os.path.exists(full_path):
            print(f"[SKIP] Já existe: {full_path}")
            continue

        # XML
        xml = template_xml
        xml = xml.replace("MTRS1_PA", sigla)
        xml = xml.replace("<gNBId>5331131</gNBId>", f"<gNBId>{gnbid}</gNBId>")
        xml = xml.replace("<mnc>11</mnc>", f"<mnc>{mnc}</mnc>")

        # Salvar
        with open(full_path, "w", encoding="utf-8") as f:
            f.write(xml)

        print(f"[OK] {full_path}")
        total += 1

    except Exception as e:
        print(f"[ERRO] Linha {index}: {e}")

print(f"\nTotal gerado: {total}")