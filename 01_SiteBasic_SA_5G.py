from validacao_erbs import filtrar_erbs_validas
import pandas as pd
import os

# ==============================
# CONFIG
# ==============================
RFP_FILE = "RFP_MASTER.xlsx"
IP_FILE = "IP.xlsx"
TEMPLATE_FILE = "01_SiteBasic_SA.xml"

COL_SIGLA = "[P]SIGLA_ERB_UF"
COL_MODELO = "[P]MODELO_CONTROLADORA"

# ==============================
# FUNÇÕES
# ==============================

def encontrar_aba(file, nome_procurado):
    xls = pd.ExcelFile(file)
    for aba in xls.sheet_names:
        if nome_procurado.lower() in aba.lower():
            return aba
    return xls.sheet_names[0]


def validar_colunas(df, colunas, nome_arquivo):
    for col in colunas:
        if col not in df.columns:
            raise ValueError(f"Coluna '{col}' não encontrada em {nome_arquivo}")


def map_controladora(modelo):
    modelo = str(modelo)
    if "6655" in modelo or "6672" in modelo:
        return "TN_IDL_C"
    elif "6647" in modelo or "6651" in modelo:
        return "TN_IDL_B"
    return "TN_IDL_B"


def extrair_vlan(label):
    return str(label).split("_")[-1]


def limpar_gateway(ip):
    return str(ip).split("/")[0]


def normalizar_label(valor):
    return str(valor).replace("\xa0", "").replace(" ", "")


def buscar_linha(df, texto):
    labels = df["LABEL"].apply(normalizar_label)
    texto = normalizar_label(texto)
    resultado = df[labels.str.contains(texto, na=False)]
    if resultado.empty:
        return None
    return resultado.iloc[0]


def encontrar_coluna(df, palavras):
    for col in df.columns:
        for p in palavras:
            if p in col:
                return col
    return None


# ==============================
# LEITURA
# ==============================

print("🔎 Lendo arquivos...")

aba_rfp = encontrar_aba(RFP_FILE, "5G")
aba_ip = encontrar_aba(IP_FILE, "")

df_rfp = pd.read_excel(RFP_FILE, sheet_name=aba_rfp)
df_rfp = filtrar_erbs_validas(df_rfp)
df_ip = pd.read_excel(IP_FILE, sheet_name=aba_ip)

print(f"✔ Aba RFP: {aba_rfp}")
print(f"✔ Aba IP: {aba_ip}")

# ==============================
# VALIDAÇÃO
# ==============================

validar_colunas(df_rfp, [COL_SIGLA, COL_MODELO], RFP_FILE)
validar_colunas(df_ip, ["LABEL", "ENDEREÇO_IP", "TECNOLOGIA"], IP_FILE)

# ==============================
# FILTRO 5G
# ==============================

df_ip_5g = df_ip[df_ip["TECNOLOGIA"].astype(str).str.upper() == "5G"]

# ==============================
# DETECTAR COLUNA DE SITE
# ==============================

col_site = encontrar_coluna(df_ip_5g, ["SIGLA", "SITE", "ERB"])

if not col_site:
    raise Exception("Não encontrei coluna de ligação com ERB no IP.xlsx")

# ==============================
# REMOVER DUPLICIDADE RFP
# ==============================

df_rfp_unico = df_rfp.drop_duplicates(subset=[COL_SIGLA])

# ==============================
# LOOP
# ==============================

for i, row in df_rfp_unico.iterrows():

    try:
        SIGLA_ERB_UF = str(row[COL_SIGLA]).strip()
        MODELO = row[COL_MODELO]

        print(f"\n[INFO] ERB: {SIGLA_ERB_UF}")

        porta = map_controladora(MODELO)

        # ==========================
        # FILTRAR IP POR ERB
        # ==========================
        ip_erb = df_ip_5g[df_ip_5g[col_site].astype(str).str.contains(SIGLA_ERB_UF, na=False)]
        ip_erb_todos = df_ip[df_ip[col_site].astype(str).str.contains(SIGLA_ERB_UF, na=False)]

        if ip_erb.empty:
            print("  [SKIP] Sem IP")
            continue

        grupos = ip_erb.groupby("SIGLA_LOGICA")

        contador = 1

        for sigla_logica, df_logica in grupos:

            print(f"  → LOGICA: {sigla_logica}")

            # ==========================
            # S1
            # ==========================
            df_logica_todos = ip_erb_todos[
                ip_erb_todos["SIGLA_LOGICA"].astype(str) == str(sigla_logica)
            ]

            s1 = buscar_linha(df_logica, "5G_MOBILE-DATA")
            x2 = buscar_linha(df_logica, "5G_MOBILE-CONTROL")
            oam = buscar_linha(df_logica, "5G_MOBILE-ACCESS-MGM")
            if oam is None:
                oam = buscar_linha(df_logica_todos, "MOBILE-ACCESS-MGM")

            if s1 is None or x2 is None or oam is None:
                print("    [SKIP] VLAN não encontrada")
                continue

            vlan_s1 = extrair_vlan(s1["LABEL"])
            ip_s1 = s1["ENDEREÇO_IP"]

            vlan_x2 = extrair_vlan(x2["LABEL"])
            ip_x2 = x2["ENDEREÇO_IP"]

            vlan_oam = extrair_vlan(oam["LABEL"])
            ip_oam = oam["ENDEREÇO_IP"]

            gw_s1_row = buscar_linha(df_logica, f"5G_Gateway_{vlan_s1}")
            gw_x2_row = buscar_linha(df_logica, f"5G_Gateway_{vlan_x2}")

            gw_oam_row = buscar_linha(df_logica_todos, f"Gateway_{vlan_oam}")

            if gw_s1_row is None or gw_x2_row is None or gw_oam_row is None:
                print("    [SKIP] Gateway não encontrado")
                continue

            gw_s1 = limpar_gateway(gw_s1_row["ENDEREÇO_IP"])
            gw_x2 = limpar_gateway(gw_x2_row["ENDEREÇO_IP"])
            gw_oam = limpar_gateway(gw_oam_row["ENDEREÇO_IP"])

            # ==========================
            # TEMPLATE
            # ==========================
            with open(TEMPLATE_FILE, "r", encoding="utf-8") as f:
                xml = f.read()

            xml = xml.replace("STRI1_PA", SIGLA_ERB_UF)
            xml = xml.replace("TN_IDL_B", porta)

            xml = xml.replace("<vlanId>3650</vlanId>", f"<vlanId>{vlan_s1}</vlanId>", 1)
            xml = xml.replace("<vlanId>3645</vlanId>", f"<vlanId>{vlan_x2}</vlanId>", 1)
            xml = xml.replace("<vlanId>3640</vlanId>", f"<vlanId>{vlan_oam}</vlanId>", 1)

            xml = xml.replace("10.0.34.15/31", str(ip_s1))
            xml = xml.replace("10.0.34.14", str(gw_s1))

            xml = xml.replace("10.0.3.15/31", str(ip_x2))
            xml = xml.replace("10.0.3.14", str(gw_x2))

            xml = xml.replace("172.29.184.66/31", str(ip_oam))
            xml = xml.replace("172.29.184.65", str(gw_oam))

            # ==========================
            # SALVAR
            # ==========================
            pasta = os.path.join(".", SIGLA_ERB_UF)
            os.makedirs(pasta, exist_ok=True)

            nome = f"01_SiteBasic_SA_5G_{SIGLA_ERB_UF}.xml"
            caminho = os.path.join(pasta, nome)

            contador += 1

            with open(caminho, "w", encoding="utf-8") as f:
                f.write(xml)

            print(f"    ✅ {nome}")

    except Exception as e:
        print(f"❌ ERRO {SIGLA_ERB_UF}: {e}")

print("\n🎯 FINALIZADO")
