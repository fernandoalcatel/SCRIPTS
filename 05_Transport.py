from validacao_erbs import filtrar_erbs_validas
import pandas as pd
import os

# === ARQUIVOS ===
excel_rfp = "RFP_MASTER.xlsx"
xml_template = "05_Transport_MHMS1_AM.xml"

# === LER XML BASE ===
with open(xml_template, "r", encoding="utf-8") as f:
    xml_base = f.read()

# === LER PLANILHA (ABA 4G) ===
df = pd.read_excel(excel_rfp, sheet_name="4G")
df = filtrar_erbs_validas(df)

# === ENCONTRAR COLUNA SIGLA ===
col_sigla = None
for c in df.columns:
    if "SIGLA" in c.upper():
        col_sigla = c
        break

if not col_sigla:
    raise Exception("❌ Coluna SIGLA_ERB_UF não encontrada")

# === PEGAR SIGLAS ÚNICAS 🔥 ===
siglas = df[col_sigla].dropna().astype(str).str.strip().unique()

# === GERAR XML ===
for sigla in siglas:

    pasta = sigla

    # verificar pasta
    if not os.path.exists(pasta):
        print(f"⚠️ Pasta não encontrada: {pasta}")
        continue

    # substituir no XML
    xml = xml_base.replace("MHMS1_AM", sigla)

    # nome do arquivo
    nome = f"05_Transport_{sigla}.xml"
    caminho = os.path.join(pasta, nome)

    # salvar
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(xml)

    print(f"✅ {sigla} -> {nome}")

print("\n🚀 FINALIZADO")