import subprocess
import sys
import os
import shutil
import re

# ==============================
# 📜 SCRIPTS
# ==============================
scripts = [
    "00_Onsite.py",
    "01_SiteBasic_IP_29.py",
    "02_SiteEquipment.py",
    "05_Transport.py",
    "06_RN_ENBF.py",
    "08_Cell_air_radio_TDD.py",
    "08_RILINK_TDD.py",
    "RELATION_TDD.py"
    
]

# ==============================
# 📁 BASE
# ==============================
BASE_DIR = r"C:\SCRIPTS"


def remover_linhas_antenas_tx(arquivo):
    with open(arquivo, "r", encoding="utf-8") as f:
        conteudo = f.read()

    novo_conteudo = re.sub(
        r"(?m)^\s*(noOfTxAntennas|noORTxAntennas)\b.*\r?\n?",
        "",
        conteudo
    )

    if novo_conteudo != conteudo:
        with open(arquivo, "w", encoding="utf-8") as f:
            f.write(novo_conteudo)


def limpar_antenas_tx_geradas():
    for erb in os.listdir(BASE_DIR):
        erb_path = os.path.join(BASE_DIR, erb)

        if not os.path.isdir(erb_path) or "_" not in erb:
            continue

        for file in os.listdir(erb_path):
            file_path = os.path.join(erb_path, file)

            if (
                os.path.isfile(file_path)
                and file.lower().startswith("08_cell_air_radio")
                and file.lower().endswith((".mos", ".xml"))
            ):
                remover_linhas_antenas_tx(file_path)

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

limpar_antenas_tx_geradas()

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

print("\n✅ FINALIZADO COM SUCESSO")
