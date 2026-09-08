import pandas as pd
import os

# === ARQUIVOS ===
excel_rfp = "RFP_MASTER.xlsx"
xml_template = "06_RN_ENBF_MHMS1_AM.xml"

# === LER XML BASE ===
with open(xml_template, "r", encoding="utf-8") as f:
    xml_base = f.read()

# === LER PLANILHA ===
df = pd.read_excel(excel_rfp, sheet_name="4G")

# === FUNÇÃO PARA ENCONTRAR COLUNA ===
def find_col(df, keyword):
    for c in df.columns:
        if keyword in str(c).upper():
            return c
    return None

# === MAPEAR COLUNAS ===
col_sigla = find_col(df, "SIGLA")
col_enb = find_col(df, "ENODEB")
col_mcc = find_col(df, "MCC")
col_mnc = find_col(df, "MNC")

if not col_sigla:
    raise Exception("❌ SIGLA não encontrada")

# remover duplicados mantendo dados associados
df = df.dropna(subset=[col_sigla])
df = df.drop_duplicates(subset=[col_sigla])

# === GERAR XML ===
for _, row in df.iterrows():

    sigla = str(row[col_sigla]).strip()
    pasta = sigla

    if not os.path.exists(pasta):
        print(f"⚠️ Pasta não encontrada: {pasta}")
        continue

    xml = xml_base

    # === SUBSTITUIÇÕES ===
    xml = xml.replace("MHMS1_AM", sigla)

    # eNBId
    if col_enb:
        enb = str(row[col_enb]).strip()
        xml = xml.replace("<eNBId>321133</eNBId>", f"<eNBId>{enb}</eNBId>")

    # MCC
    if col_mcc:
        mcc = str(row[col_mcc]).strip()
        xml = xml.replace("<mcc>724</mcc>", f"<mcc>{mcc}</mcc>")

    # MNC
    if col_mnc:
        mnc = str(row[col_mnc]).strip()
        xml = xml.replace("<mnc>11</mnc>", f"<mnc>{mnc}</mnc>")

    # === SALVAR ===
    nome = f"06_RN_ENBF_{sigla}.xml"
    caminho = os.path.join(pasta, nome)

    with open(caminho, "w", encoding="utf-8") as f:
        f.write(xml)

    print(f"✅ {sigla} -> {nome}")

print("\n🚀 FINALIZADO")