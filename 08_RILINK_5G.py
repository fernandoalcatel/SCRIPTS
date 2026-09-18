from validacao_erbs import filtrar_erbs_validas
from valores_inteiros import inteiro_texto
import pandas as pd
import os

# ===== CONFIG =====
excel_path = "RFP_MASTER.xlsx"
template_path = "08_RILINK_5G.mos"

# ===== LOAD =====
df = pd.read_excel(excel_path, sheet_name="5G")
df = filtrar_erbs_validas(df)

with open(template_path, "r", encoding="utf-8") as f:
    conteudo = f.read()

# ===== PEGAR RRU ÚNICAS =====
df_unique = df.drop_duplicates(subset=["RRU"])

rrus = df_unique["RRU"].map(lambda valor: inteiro_texto(valor, "RRU")).tolist()
riports = df_unique["[RIPORT]"].astype(str).tolist()

# ===== VALORES DO TEMPLATE =====
rru_template = ["37", "39", "41"]
riport_template = ["K", "L", "M"]

# ===== SUBSTITUIÇÃO CONTROLADA =====
for i in range(min(len(rrus), len(rru_template))):

    conteudo = conteudo.replace(f"Rilink {rru_template[i]}", f"Rilink {rrus[i]}")
    conteudo = conteudo.replace(f"RiLink={rru_template[i]}", f"RiLink={rrus[i]}")
    conteudo = conteudo.replace(f"AIR-{rru_template[i]}", f"AIR-{rrus[i]}")
    conteudo = conteudo.replace(f"RiLink={rru_template[i]}$", f"RiLink={rrus[i]}$")

    conteudo = conteudo.replace(f"RiPort={riport_template[i]}", f"RiPort={riports[i]}")

# ===== SALVAR POR UF =====
for sigla in df["[P]SIGLA_ERB_UF"].unique():

    pasta_saida = sigla

    if not os.path.exists(pasta_saida):
        print(f"⚠ Pasta não encontrada: {pasta_saida}")
        continue

    caminho = os.path.join(pasta_saida, f"08_RILINK_5G_{sigla}.mos")

    with open(caminho, "w", encoding="utf-8") as f:
        f.write(conteudo)

    print(f"✔ Gerado: {caminho}")

print("\n✔ Processo finalizado!")