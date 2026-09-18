from valores_inteiros import inteiro_texto
from openpyxl import load_workbook
import os

# =========================
# ARQUIVOS
# =========================
excel_path = "RFP_MASTER.xlsx"
template_path = "04_RN_GNBCUUP_5G.xml"

# =========================
# CARREGAR EXCEL
# =========================
wb = load_workbook(excel_path, data_only=True)
ws = wb["5G"]

# Cabeçalho
headers = [cell.value for cell in ws[1]]

def col(nome):
    return headers.index(nome)

# Índices
idx_sigla = col('[P]SIGLA_ERB_UF')
idx_gnb   = col('[P]GNODEB_ID')
idx_mnc   = col('[P]MNC')

# =========================
# LER TEMPLATE (1x só)
# =========================
with open(template_path, "r", encoding="utf-8") as f:
    template_xml = f.read()

# =========================
# CONTROLE DE DUPLICIDADE
# =========================
erbs_processadas = set()

total = 0
ignorados = 0

# =========================
# LOOP NAS LINHAS (a partir da linha 2)
# =========================
for i, row in enumerate(ws.iter_rows(min_row=2), start=2):

    try:
        sigla = str(row[idx_sigla].value).strip()
        if sigla.lower() in ("", "nan", "nat", "none", "<na>"):
            continue
        gnb   = inteiro_texto(row[idx_gnb].value, "gNBId")
        mnc   = inteiro_texto(row[idx_mnc].value, "MNC")

        # Validação
        if not sigla or sigla.lower() == "nan":
            print(f"[Linha {i}] SIGLA vazia, pulando...")
            continue

        # =========================
        # EVITAR DUPLICADO (EXCEL)
        # =========================
        if sigla in erbs_processadas:
            print(f"[SKIP] ERB duplicada: {sigla}")
            ignorados += 1
            continue

        erbs_processadas.add(sigla)

        # =========================
        # PASTA
        # =========================
        os.makedirs(sigla, exist_ok=True)

        # =========================
        # NOME DO ARQUIVO
        # =========================
        file_name = f"04_RN_GNBCUUP_5G_{sigla}.xml"
        output_path = os.path.join(sigla, file_name)

        # =========================
        # EVITAR SOBRESCREVER
        # =========================
        if os.path.exists(output_path):
            print(f"[SKIP] Já existe: {output_path}")
            ignorados += 1
            continue

        # =========================
        # GERAR XML
        # =========================
        xml = template_xml
        xml = xml.replace("MCH31_MA", sigla)
        xml = xml.replace("5381721", gnb)
        xml = xml.replace("<mnc>11</mnc>", f"<mnc>{mnc}</mnc>")

        # =========================
        # SALVAR
        # =========================
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(xml)

        print(f"[OK] {output_path}")
        total += 1

    except Exception as e:
        print(f"[ERRO] Linha {i}: {e}")

# =========================
# RESUMO
# =========================
print("\n==============================")
print(f"Gerados: {total}")
print(f"Ignorados: {ignorados}")
print("==============================")