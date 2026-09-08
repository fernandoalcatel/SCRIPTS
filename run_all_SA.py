import subprocess
import sys
import os
import shutil

# ==============================
# 📜 SCRIPTS
# ==============================
scripts = [
    "00_Onsite_SA_5G.py",
    "01_SiteBasic_SA_5G.py",
    "02_SiteEquipment_SA_5G.py",
    "03_TN_SA_5G.py",
    "04_RN_GNBCUCP_SA_5G.py",
    "04_RN_GNBCUUP_5G.py",
    "04_RN_GNBDU_5G.py",
    "08_mmWave_NRCell_create_script.py",
    "08_RILINK_5G.py",
    "Preenche Vizinha 4G 5G a partir do RFP_MASTER.py",
    r"C:\python\ATIVO_PREVISTO\ATIVO_PREVISTO_REV_4.py"
]

# ==============================
# 📁 BASE
# ==============================
BASE_DIR = r"C:\SCRIPTS"

# ==============================
# 🔎 CLASSIFICAÇÃO 5G
# ==============================
def is_5g(filename):
    name = filename.upper()
    return any(tag in name for tag in ["5G", "NR", "DSS", "MMWAVE","00","02"])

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
# 📦 ORGANIZA (MOVE REAL)
# ==============================
print("\n📦 Organizando ERBs (movendo arquivos)...\n")

for erb in os.listdir(BASE_DIR):

    erb_path = os.path.join(BASE_DIR, erb)

    if not os.path.isdir(erb_path):
        continue

    if "_" not in erb:
        continue

    print(f"\n📡 ERB: {erb}")

    dir_5g = os.path.join(erb_path, "5G")
    os.makedirs(dir_5g, exist_ok=True)

    for file in os.listdir(erb_path):

        file_path = os.path.join(erb_path, file)

        # ignora pastas
        if os.path.isdir(file_path):
            continue

        # evita mover se já estiver dentro da pasta 5G
        if file_path.startswith(dir_5g):
            continue

        if is_5g(file):
            dest = os.path.join(dir_5g, file)

            try:
                shutil.move(file_path, dest)
                print(f"➡️ Movido para 5G: {file}")
            except Exception as e:
                print(f"❌ Erro ao mover {file}: {e}")
        else:
            print(f"📄 Mantido na raiz: {file}")

# ==============================
# 🚀 FINAL
# ==============================
final_script = r"C:\SCRIPTS\COPIA_ARQUIVO_VIZINHA.py"

print(f"\n▶ Executando etapa final...\n")

result = subprocess.run([sys.executable, final_script])

if result.returncode != 0:
    print("❌ Erro no script final")
    sys.exit(1)

print("\n✅ FINALIZADO COM SUCESSO")