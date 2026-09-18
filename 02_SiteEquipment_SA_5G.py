from validacao_erbs import filtrar_erbs_validas
import pandas as pd
import os
import re

# === ARQUIVOS ===
excel_rfp = "RFP_MASTER.xlsx"

template_default = "02_SiteEquipment_MHMS1_AM.xml"
template_6651 = "02_SiteEquipment_6651.xml"
template_6647 = "02_SiteEquipment_6647.xml"

# === FUNÇÃO PARA ENCONTRAR COLUNA ===
def find_col(df, keyword):
    for c in df.columns:
        if keyword in c.upper():
            return c
    return None

# === LER PLANILHA (ABA 4G) ===
df = pd.read_excel(excel_rfp, sheet_name="5G")
df = filtrar_erbs_validas(df)

# === MAPEAR COLUNAS ===
col_sigla = find_col(df, "SIGLA_ERB_UF")
col_modelo = find_col(df, "MODELO_CONTROLADORA")

if not col_sigla:
    raise Exception("❌ Coluna SIGLA_ERB_UF não encontrada")

if not col_modelo:
    raise Exception("❌ Coluna MODELO_CONTROLADORA não encontrada")

# === MAPA SIGLA -> MODELO ===
sigla_modelo = {}

for _, row in df.iterrows():
    if pd.notna(row[col_sigla]):
        sigla = str(row[col_sigla]).strip()
        modelo = str(row[col_modelo]).strip() if pd.notna(row[col_modelo]) else ""
        sigla_modelo[sigla] = modelo

# === GERAR XML ===
for sigla, modelo in sigla_modelo.items():

    pasta = sigla

    if not os.path.exists(pasta):
        print(f"⚠️ Pasta não encontrada: {pasta}")
        continue

    # === ESCOLHER TEMPLATE ===
    if "6647" in modelo:
        template_file = template_6647
    elif "6651" in modelo:
        template_file = template_6651
    else:
        template_file = template_default

    # === VALIDAR TEMPLATE ===
    if not os.path.exists(template_file):
        print(f"❌ Template não encontrado: {template_file}")
        continue

    # === LER TEMPLATE ===
    with open(template_file, "r", encoding="utf-8") as f:
        xml = f.read()

    # === 🔥 SUBSTITUIÇÃO DA ERB (ROBUSTA) ===
    
    # 1. Substituições conhecidas
    possiveis_erbs = ["MCBE1_MA", "MCH31_MA"]
    for erb_padrao in possiveis_erbs:
        xml = xml.replace(erb_padrao, sigla)

    # 2. Fallback com regex (qualquer padrão XXXX_UF)
    xml = re.sub(r"[A-Z0-9]+_[A-Z]{2}", sigla, xml)

    # === SALVAR ===
    nome = f"02_SiteEquipment_{sigla}.xml"
    caminho = os.path.join(pasta, nome)

    with open(caminho, "w", encoding="utf-8") as f:
        f.write(xml)

    print(f"✅ {sigla} ({modelo}) -> {nome}")

print("\n🚀 FINALIZADO COM TODAS AS REGRAS")