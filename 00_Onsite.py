from validacao_erbs import filtrar_erbs_validas
import pandas as pd
import os

arquivo_excel = "RFP_MASTER.xlsx"
abas = ["4G"]

# XML BASE (com MHMS1_AM como placeholder)
xml_base = """<?xml version="1.0" encoding="UTF-8"?><summary:AutoIntegrationRbsSummaryFile xmlns:summary="http://www.ericsson.se/RbsSummaryFileSchema" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:schemaLocation="http://www.ericsson.se/RbsSummaryFileSchemaSummaryFile.xsd">
<Format revision="F" />
<ConfigurationFiles upgradePackageFilePath="/RadioNode_CXP2010174_2_R32J12_25.Q2" siteEquipmentFilePath="02_SiteEquipment_MHMS1_AM.xml" siteBasicFilePath="01_SiteBasic_MHMS1_AM.xml" />
</summary:AutoIntegrationRbsSummaryFile>
"""

def find_col(df, keyword):
    for c in df.columns:
        if keyword in c.upper():
            return c
    return None

siglas = set()

# === LER PLANILHA ===
for aba in abas:
    df = pd.read_excel(arquivo_excel, sheet_name=aba)
    df = filtrar_erbs_validas(df)

    col_sigla = find_col(df, "SIGLA")

    if not col_sigla:
        raise Exception(f"Coluna SIGLA não encontrada na aba {aba}")

    for valor in df[col_sigla]:
        sigla = str(valor).strip()

        if sigla and sigla.lower() != "nan":
            siglas.add(sigla)

# === GERAR PASTAS + XML ===
for sigla in siglas:

    # criar pasta com nome da SIGLA
    os.makedirs(sigla, exist_ok=True)

    # substituir no XML
    xml_content = xml_base.replace("MHMS1_AM", sigla)

    # nome do arquivo
    nome_arquivo = f"00_Onsite_RBSSummary_{sigla}.xml"
    caminho = os.path.join(sigla, nome_arquivo)

    with open(caminho, "w", encoding="utf-8") as f:
        f.write(xml_content)

    print(f"{sigla} -> {nome_arquivo}")

print(f"\n✅ Total gerado: {len(siglas)}")