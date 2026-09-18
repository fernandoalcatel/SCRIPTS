from validacao_erbs import filtrar_erbs_validas
import pandas as pd
import os
import re

excel_file = "RFP_MASTER.xlsx"
template_file = "08_Nbiot_Cell_create_script.xml"

# Ler Excel
df = pd.read_excel(excel_file, sheet_name="IOT")
df = filtrar_erbs_validas(df)

# Ler template original (SEM ALTERAR)
with open(template_file, "r", encoding="utf-8") as f:
    template_xml = f.read()

# Extrair bloco NbIotCell original
pattern = re.compile(r"<NbIotCell>.*?</NbIotCell>", re.DOTALL)
nbiot_template = pattern.findall(template_xml)[0]

# Função remover primeira letra
def trim_sigla(sigla):
    return sigla[1:] if isinstance(sigla, str) else sigla

# Agrupar por site
grouped = df.groupby("[P]SIGLA_ERB_UF")

for site, group in grouped:

    nb_cells_final = ""

    for _, row in group.iterrows():

        sigla_logica = str(row["[P]SIGLA_LOGICA"])
        sigla_trim = trim_sigla(sigla_logica)

        bloco = nbiot_template

        # Substituições (mantendo estrutura original)
        bloco = bloco.replace("MCH31_MA", site)
        bloco = bloco.replace("5CH311", sigla_logica)
        bloco = bloco.replace("<cellId>151</cellId>", f"<cellId>{int(row['[P]CELL_ID'])}</cellId>")
        bloco = bloco.replace("ZCH311", f"Z{sigla_trim}")
        bloco = bloco.replace("<physicalLayerCellId>341</physicalLayerCellId>", f"<physicalLayerCellId>{int(row['[P]PCI'])}</physicalLayerCellId>")
        bloco = bloco.replace("<tac>29806</tac>", f"<tac>{int(row['[P]TAC'])}</tac>")
        bloco = bloco.replace("<mnc>11</mnc>", f"<mnc>{int(row['[P]MNC'])}</mnc>")

        # EARFCN (se quiser usar do Excel)
        bloco = bloco.replace("<earfcndl>9510</earfcndl>", f"<earfcndl>{int(row['[P]DL_EARFCN'])}</earfcndl>")
        bloco = bloco.replace("<earfcnul>27510</earfcnul>", f"<earfcnul>{int(row['[P]UL_EARFCN'])}</earfcnul>")

        nb_cells_final += bloco + "\n"

    # Substituir managedElementId
    final_xml = template_xml.replace("MCH31_MA", site)

    # Remover blocos originais e inserir novos
    final_xml = pattern.sub("", final_xml)
    final_xml = final_xml.replace("</ENodeBFunction>", nb_cells_final + "\n</ENodeBFunction>")

    # Criar pasta
    os.makedirs(site, exist_ok=True)

    output_file = os.path.join(site, f"08_Nbiot_Cell_create_script{site}.xml")

    with open(output_file, "w", encoding="utf-8") as f:
        f.write(final_xml)

    print(f"OK: {output_file}")