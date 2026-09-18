from validacao_erbs import filtrar_erbs_validas
import pandas as pd
import os

# =========================
# CONFIGURAÇÕES
# =========================
TEMPLATE_PATH = "03_TN_DSS_5G.xml"
EXCEL_PATH = "RFP_MASTER.xlsx"
SHEET_NAME = "5G"

OUTPUT_BASE_DIR = "."

# =========================
# FUNÇÕES
# =========================
def carregar_template(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def carregar_excel(path, sheet):
    df = pd.read_excel(path, sheet_name=sheet)
    df = filtrar_erbs_validas(df)

    # 🔥 remover duplicados por ERB
    df = df.drop_duplicates(subset=["[P]SIGLA_ERB_UF"])

    return df


def tratar_valor(valor):
    if pd.isna(valor):
        return ""
    return str(valor).strip()


def aplicar_substituicoes(xml, row):
    sigla = tratar_valor(row["[P]SIGLA_ERB_UF"])

    if not sigla:
        raise ValueError("SIGLA_ERB_UF inválida")

    xml = xml.replace(
        "<managedElementId>MCH31_MA</managedElementId>",
        f"<managedElementId>{sigla}</managedElementId>"
    )

    xml = xml.replace(
        "ManagedElement=MCH31_MA",
        f"ManagedElement={sigla}"
    )

    return xml, sigla


def salvar_arquivo(xml, sigla):
    nome_arquivo = f"03_TN_DSS_5G_{sigla}.xml"
    pasta_destino = os.path.join(OUTPUT_BASE_DIR, sigla)

    # ✅ cria pasta automaticamente
    os.makedirs(pasta_destino, exist_ok=True)

    caminho_completo = os.path.join(pasta_destino, nome_arquivo)

    # 🚫 não sobrescrever
    if os.path.exists(caminho_completo):
        return None, caminho_completo

    with open(caminho_completo, "w", encoding="utf-8") as f:
        f.write(xml)

    return True, caminho_completo


# =========================
# EXECUÇÃO
# =========================
def main():
    print("Iniciando geração de XML...")

    template = carregar_template(TEMPLATE_PATH)
    df = carregar_excel(EXCEL_PATH, SHEET_NAME)

    total = 0
    ignorados = 0

    for index, row in df.iterrows():

        try:
            xml_final, sigla = aplicar_substituicoes(template, row)

            status, caminho = salvar_arquivo(xml_final, sigla)

            if status is None:
                print(f"[SKIP] Já existe: {caminho}")
                ignorados += 1
                continue

            print(f"[OK] {caminho}")
            total += 1

        except Exception as e:
            print(f"[ERRO] Linha {index}: {e}")

    print("\n==============================")
    print(f"Gerados: {total}")
    print(f"Ignorados: {ignorados}")
    print("==============================")


# =========================
# START
# =========================
if __name__ == "__main__":
    main()