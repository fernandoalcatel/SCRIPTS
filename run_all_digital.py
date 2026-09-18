"""Mesmo fluxo TDD, com bloco de celula FDD do run_all.py."""
import subprocess
import sys
import os
import shutil
import re
import pandas as pd
from validacao_erbs import filtrar_erbs_validas
from pathlib import Path
from datetime import datetime


def ajustar_relations_digitais(base_dir):
    """A copia final pode trazer relations antigas; normaliza so os sites do RFP."""
    base = Path(base_dir)
    df = filtrar_erbs_validas(pd.read_excel(base / "RFP_MASTER.xlsx", sheet_name="4G"))
    for site in df["[P]SIGLA_ERB_UF"].unique():
        pasta = base / site / "RELATION"
        for arquivo in pasta.glob("*.mos"):
            texto = arquivo.read_text(encoding="utf-8")
            novo, quantidade = re.subn(r"\bEUtranCellTDD(?=\s*=)", "EUtranCellFDD", texto, flags=re.I)
            if quantidade:
                backup = base / "backups" / ("relation_digital_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f")) / site
                backup.mkdir(parents=True, exist_ok=True)
                shutil.copy2(arquivo, backup / arquivo.name)
                arquivo.write_text(novo, encoding="utf-8")
                print(f"RELATION digital FDD: {arquivo} ({quantidade} referencias ajustadas)")


def arquivar_cell_tdd_antigo(base_dir, erb):
    """Retira CELL TDD antigo da saida somente apos gerar o CELL digital."""
    base = Path(base_dir).resolve()
    site = (base / erb).resolve()
    if site.parent != base:
        raise ValueError(f"Pasta de ERB fora do diretorio base: {erb}")
    if not (site / f"08_Cell_air_radio_digital_{erb}.mos").is_file():
        return
    nome = f"08_Cell_air_radio_TDD_{erb}.mos"
    backup = base / "backups" / ("cell_tdd_antigo_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f")) / erb
    for pasta in (site, site / "4G"):
        antigo = pasta / nome
        if antigo.is_file():
            if antigo.resolve().parent not in (site, site / "4G"):
                raise ValueError(f"Arquivo fora da pasta da ERB: {antigo}")
            destino = backup / ("raiz" if pasta == site else "4G") / nome
            destino.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(antigo), str(destino))
            print(f"CELL TDD antigo arquivado: {destino}")

# ==============================
# 📜 SCRIPTS
# ==============================
scripts = [
    "00_Onsite.py",
    "01_SiteBasic.py",
    "02_SiteEquipment.py",
    "05_Transport.py",
    "06_RN_ENBF.py",
    "08_Cell_air_radio_digital.py",
    "08_RILINK_TDD.py",
    "RELATION_FDD.py"
    
]

# ==============================
# 📁 BASE
# ==============================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE_DIR)
os.environ["PYTHONIOENCODING"] = "utf-8"
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


# ==============================
# ▶ EXECUTA SCRIPTS
# ==============================
print("\n▶ Executando scripts...\n")

for script in scripts:
    print(f"▶ {script}")

    result = subprocess.run([sys.executable, script])

    if result.returncode != 0:
        print(f"❌ Erro ao executar {script}")
        sys.exit(1)


# ==============================
# 📦 ORGANIZA (MOVE PARA 4G)
# ==============================
print("\n📦 Organizando arquivos nas ERBs...\n")

for erb in os.listdir(BASE_DIR):

    erb_path = os.path.join(BASE_DIR, erb)

    # valida pasta
    if not os.path.isdir(erb_path):
        continue

    if "_" not in erb:
        continue

    print(f"\n📡 ERB: {erb}")

    dir_4g = os.path.join(erb_path, "4G")

    # cria subpasta 4G
    os.makedirs(dir_4g, exist_ok=True)

    arquivar_cell_tdd_antigo(BASE_DIR, erb)

    # percorre arquivos da raiz da ERB
    for file in os.listdir(erb_path):

        file_path = os.path.join(erb_path, file)

        # ignora pastas (inclusive a 4G recém criada)
        if os.path.isdir(file_path):
            continue

        dest = os.path.join(dir_4g, file)

        print(f"➡️ Movendo para 4G: {file}")

        try:
            shutil.move(file_path, dest)
        except Exception as e:
            print(f"❌ Erro ao mover {file}: {e}")

# ==============================
# 🚀 ETAPA FINAL
# ==============================
final_script = r"C:\SCRIPTS\COPIA_ARQUIVO_VIZINHA.py"

print(f"\n▶ Executando etapa final...\n")

result = subprocess.run([sys.executable, final_script])

if result.returncode != 0:
    print("❌ Erro no script final")
    sys.exit(1)

ajustar_relations_digitais(BASE_DIR)

print("\n✅ FINALIZADO COM SUCESSO")
