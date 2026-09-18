"""Fluxo 4G FDD digital: AIR/Transceiver e RiLink AIR; demais etapas do run_all."""
from validacao_erbs import filtrar_erbs_validas
import os
import shutil
import subprocess
import sys

import pandas as pd


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE_DIR)
os.environ["PYTHONIOENCODING"] = "utf-8"
RFP_FILE = os.path.join(BASE_DIR, "RFP_MASTER.xlsx")


def rfp_tem_dados(sheet_name, required_columns):
    try:
        df = pd.read_excel(RFP_FILE, sheet_name=sheet_name)
        df = filtrar_erbs_validas(df)
    except ValueError:
        return False

    df.columns = df.columns.astype(str).str.strip()
    missing = [col for col in required_columns if col not in df.columns]
    if missing:
        return False

    return not df[required_columns].dropna(how="all").empty


def is_5g(filename):
    name = filename.upper()
    return any(tag in name for tag in ["5G", "NR", "DSS", "MMWAVE"])


tem_5g = rfp_tem_dados("5G", ["[P]SIGLA_ERB_UF", "[P]SIGLA_LOGICA"])

scripts_4g = [
    "00_Onsite.py",
    "01_SiteBasic.py",
    "02_SiteEquipment.py",
    "05_Transport.py",
    "06_RN_ENBF.py",
    "08_Cell_create_digital.py",
    "08_RILINK.py",
    "08_Nbiot_Cell_create_script.py",
]

scripts_5g = [
    "01_SiteBasic_DSS_5G.py",
    "03_TN_DSS_5G.py",
    "04_RN_GNBCUCP_5G.py",
    "04_RN_GNBCUUP_5G.py",
    "04_RN_GNBDU_5G.py",
    "08_mmWave_NRCell_create_script.py",
    "08_RILINK_5G.py",
    "Preenche Vizinha 4G 5G a partir do RFP_MASTER.py",
    r"C:\python\ATIVO_PREVISTO\ATIVO_PREVISTO_REV_4.py",
]

scripts_relation_4g = [
    "RELATION_FDD.py",
]

scripts = scripts_4g + (scripts_5g if tem_5g else scripts_relation_4g)

print("\nExecutando scripts...\n")
if tem_5g:
    print("RFP_MASTER com dados 5G validos: executando fluxo 4G + 5G.")
else:
    print("RFP_MASTER sem dados 5G validos: executando fluxo 4G + RELATION.")

for script in scripts:
    print(f"> {script}")
    args = [sys.executable, script]
    if script == "08_RILINK.py":
        args.append("--digital")
    result = subprocess.run(args)

    if result.returncode != 0:
        print(f"ERRO ao executar {script}")
        sys.exit(1)

print("\nOrganizando ERBs...\n")

# Organiza somente os sites presentes no RFP e remove apenas arquivos copiados.
sites = set()
for sheet in (["4G", "5G"] if tem_5g else ["4G"]):
    frame = filtrar_erbs_validas(pd.read_excel(RFP_FILE, sheet_name=sheet))
    sites.update(frame["[P]SIGLA_ERB_UF"].dropna().astype(str))
for erb in sorted(sites):
    erb_path = os.path.join(BASE_DIR, erb)
    if not os.path.isdir(erb_path):
        continue
    for file in os.listdir(erb_path):
        file_path = os.path.join(erb_path, file)
        if not os.path.isfile(file_path) or not file.lower().endswith((".mos", ".xml")):
            continue
        arquivo_5g = is_5g(file)
        if arquivo_5g and not tem_5g:
            continue
        folder = os.path.join(erb_path, "5G" if arquivo_5g else "4G")
        os.makedirs(folder, exist_ok=True)
        shutil.copy2(file_path, os.path.join(folder, file))
        os.remove(file_path)
        print(f"Organizado: {erb}/{os.path.basename(folder)}/{file}")

final_script = r"C:\SCRIPTS\COPIA_ARQUIVO_VIZINHA.py"

print("\nExecutando etapa final...\n")

result = subprocess.run([sys.executable, final_script])

if result.returncode != 0:
    print("ERRO no script final")
    sys.exit(1)

print("\nFINALIZADO COM SUCESSO")
