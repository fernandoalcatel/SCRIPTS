from validacao_erbs import filtrar_erbs_validas
import pandas as pd
import os
import re


def inteiro_xml(valor, campo):
    texto = str(valor).strip()
    if not re.fullmatch(r"[0-9]+(?:\.0+)?", texto):
        raise ValueError(f"{campo} deve ser inteiro, recebido: {valor!r}")
    return str(int(texto.split(".")[0]))

# === ARQUIVOS ===
excel_rfp = "RFP_MASTER.xlsx"
xml_template = "06_RN_ENBF_MHMS1_AM.xml"

# === LER XML BASE ===
with open(xml_template, "r", encoding="utf-8") as f:
    xml_base = f.read()

# === LER PLANILHA ===
df = pd.read_excel(excel_rfp, sheet_name="4G")
df = filtrar_erbs_validas(df)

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
        enb = inteiro_xml(row[col_enb], "eNBId")
        xml = xml.replace("<eNBId>321133</eNBId>", f"<eNBId>{enb}</eNBId>")

    # MCC
    if col_mcc:
        mcc = inteiro_xml(row[col_mcc], "MCC")
        xml = xml.replace("<mcc>724</mcc>", f"<mcc>{mcc}</mcc>")

    # MNC
    if col_mnc:
        mnc = inteiro_xml(row[col_mnc], "MNC")
        xml = xml.replace("<mnc>11</mnc>", f"<mnc>{mnc}</mnc>")

    # === SALVAR ===
    nome = f"06_RN_ENBF_{sigla}.xml"
    caminho = os.path.join(pasta, nome)

    with open(caminho, "w", encoding="utf-8") as f:
        f.write(xml)

    print(f"✅ {sigla} -> {nome}")

print("\n🚀 FINALIZADO")
