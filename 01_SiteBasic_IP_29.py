from validacao_erbs import filtrar_erbs_validas
import pandas as pd
from pathlib import Path

# =========================
# ARQUIVOS
# =========================
TEMPLATE_FILE = "01_SiteBasic_IP_29.xml"
RFP_FILE = "RFP_MASTER.xlsx"
IP_FILE = "IP.xlsx"

# =========================
# NORMALIZAR COLUNAS
# =========================
def normalizar_colunas(df):
    df.columns = df.columns.astype(str)
    return df.rename(columns=lambda x: (
        x.strip()
         .upper()
         .replace(" ", "_")
         .replace("[P]", "")
         .replace("[", "")
         .replace("]", "")
    ))

# =========================
# REGRA TN
# =========================
def map_tn_port(modelo):
    if modelo is None:
        return None
    
    modelo = str(modelo)
    
    if "6655" in modelo or "6672" in modelo:
        return "TN_IDL_C"
    elif "6647" in modelo or "6651" in modelo:
        return "TN_IDL_B"
    else:
        return None

# =========================
# AUXILIARES
# =========================

def extrair_vlan(label):
    return str(label).split("_")[-1]

def limpar_gateway(ip):
    return str(ip).split("/")[0]

def buscar_linha(df, texto):
    result = df[df["LABEL"].str.contains(texto, na=False)]
    return result.iloc[0] if not result.empty else None

def encontrar_coluna(df, palavras):
    for col in df.columns:
        for p in palavras:
            if p in col:
                return col
    return None

# =========================
# LEITURA
# =========================

rfp = pd.read_excel(RFP_FILE, sheet_name="4G")
rfp = filtrar_erbs_validas(rfp)
rfp = normalizar_colunas(rfp)

ip = pd.read_excel(IP_FILE)
ip = normalizar_colunas(ip)

# Filtrar apenas 4G
ip = ip[ip["TECNOLOGIA"] == "4G"]

# =========================
# REMOVER DUPLICIDADE
# =========================

rfp_unico = rfp.drop_duplicates(subset=["SIGLA_ERB_UF"])

# =========================
# DETECTAR COLUNAS
# =========================

col_ip = encontrar_coluna(ip, ["IP", "ADDRESS"])
col_label = encontrar_coluna(ip, ["LABEL"])
col_site = encontrar_coluna(ip, ["SIGLA", "SITE", "ERB"])

if not col_ip or not col_label or not col_site:
    raise Exception("Colunas essenciais não encontradas no IP.xlsx")

# =========================
# LOOP PRINCIPAL
# =========================

for idx, row in rfp_unico.iterrows():

    try:
        sigla = row.get("SIGLA_ERB_UF")
        modelo = row.get("MODELO_CONTROLADORA")

        if not sigla:
            continue

        print(f"\n[INFO] ERB: {sigla}")

        tn = map_tn_port(modelo)
        if not tn:
            print("[SKIP] Modelo não mapeado")
            continue

        # =========================
        # FILTRAR IPs DA ERB
        # =========================
        ip_erb = ip[ip[col_site].str.contains(sigla, na=False)]

        if ip_erb.empty:
            print("[SKIP] Sem IP para ERB")
            continue

        # =========================
        # AGRUPAR POR SIGLA_LOGICA
        # =========================
        grupos = ip_erb.groupby("SIGLA_LOGICA")

        for sigla_logica, ip_filtrado in grupos:

            print(f"  → LOGICA: {sigla_logica}")

            # =========================
            # BUSCAR ENODEB (OAM)
            # =========================
            oam = buscar_linha(ip_filtrado, "4G_ENodeB")

            if oam is None:
                print("    [SKIP] ENODEB não encontrado")
                continue

            vlan_oam = extrair_vlan(oam[col_label])
            ip_oam = oam[col_ip]

            # =========================
            # BUSCAR GATEWAY
            # =========================
            gw_label = f"4G_Gateway_{vlan_oam}"
            gw_oam_row = buscar_linha(ip_filtrado, gw_label)

            if gw_oam_row is None:
                print("    [SKIP] Gateway não encontrado")
                continue

            gw_oam = limpar_gateway(gw_oam_row[col_ip])

            # =========================
            # TEMPLATE
            # =========================
            with open(TEMPLATE_FILE, "r", encoding="utf-8") as f:
                xml = f.read()

            # =========================
            # SUBSTITUIÇÕES
            # =========================

            # SIGLA
            xml = xml.replace("MMAC2_PA", str(sigla))

            # TN PORT
            xml = xml.replace("TN_IDL_B", tn)

            # VLAN (3 pontos)
            xml = xml.replace("<vlanId>1612</vlanId>", f"<vlanId>{vlan_oam}</vlanId>")
            xml = xml.replace("<vlanPortId>1612</vlanPortId>", f"<vlanPortId>{vlan_oam}</vlanPortId>")
            xml = xml.replace("VlanPort=1612", f"VlanPort={vlan_oam}")

            # IP + GATEWAY
            xml = xml.replace("10.158.20.131/29", str(ip_oam))
            xml = xml.replace("10.158.20.129", str(gw_oam))

            # =========================
            # SALVAR
            # =========================
            pasta = Path(str(sigla))
            pasta.mkdir(exist_ok=True)

            arquivo_saida = pasta / f"01_SiteBasic_{sigla}.xml"

            with open(arquivo_saida, "w", encoding="utf-8") as f:
                f.write(xml)

            print(f"    OK → {arquivo_saida}")

    except Exception as e:
        print(f"[ERRO] {sigla} - {e}")