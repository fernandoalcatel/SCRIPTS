from validacao_erbs import filtrar_erbs_validas
import pandas as pd
import os
import re

# === ARQUIVOS ===
excel_rfp = "RFP_MASTER.xlsx"
excel_ip = "IP.xlsx"

template_default = "01_SiteBasic_MHMS1_AM.xml"
template_6651 = "01_SiteBasic_6651.xml"

# === FUNÇÕES ===
def norm(s):
    return str(s).upper().strip()

def find_col(df, keyword):
    for c in df.columns:
        if keyword in norm(c):
            return c
    return None

def format_bool(val):
    v = str(val).strip().lower()
    return "true" if v in ["true", "1", "yes"] else "false"

def format_vlan(val):
    return str(int(float(val)))

def format_ip(val):
    return str(val).strip()

def format_ip_gateway(val):
    return str(val).strip().replace("/31", "").replace("/30", "")

def replace_router_ips(xml, router_id, interface_ip, gateway_ip):
    router_pattern = r"<Router\b[^>]*>.*?</Router>"
    match = None

    for router_match in re.finditer(router_pattern, xml, flags=re.DOTALL):
        if re.search(rf"<routerId>\s*{re.escape(router_id)}\s*</routerId>", router_match.group(0)):
            match = router_match
            break

    if not match:
        raise Exception(f"Router {router_id} nao encontrado no template")

    block = match.group(0)

    block, count_ip = re.subn(
        r"(<AddressIPv4>\s*<address>)([^<]+)(</address>)",
        lambda m: f"{m.group(1)}{interface_ip}{m.group(3)}",
        block,
        count=1,
        flags=re.DOTALL
    )

    block, count_gateway = re.subn(
        r"(<NextHop>\s*<address>)([^<]+)(</address>)",
        lambda m: f"{m.group(1)}{gateway_ip}{m.group(3)}",
        block,
        count=1,
        flags=re.DOTALL
    )

    if count_ip != 1 or count_gateway != 1:
        raise Exception(f"Enderecos do router {router_id} nao encontrados no template")

    return xml[:match.start()] + block + xml[match.end():]

def replace_ntp_server_ips(xml, ntp1_ip, ntp2_ip):
    xml = re.sub(
        r"(<ntpServerId>\s*1\s*</ntpServerId>.*?<serverAddress>)([^<]+)(</serverAddress>)",
        rf"\g<1>{ntp1_ip}\g<3>",
        xml,
        count=1,
        flags=re.DOTALL
    )
    xml = re.sub(
        r"(<ntpServerId>\s*2\s*</ntpServerId>.*?<serverAddress>)([^<]+)(</serverAddress>)",
        rf"\g<1>{ntp2_ip}\g<3>",
        xml,
        count=1,
        flags=re.DOTALL
    )
    return xml

# === REGRA CONTROLADORA ===
def get_tn_idl(modelo):
    modelo = str(modelo)

    if "6655" in modelo or "6672" in modelo:
        return "TN_IDL_C"
    elif "6647" in modelo or "6651" in modelo:
        return "TN_IDL_B"
    else:
        print(f"AVISO: Modelo desconhecido para TN_IDL: {modelo}")
        return "TN_IDL_B"

# === LER RFP ===
df = pd.read_excel(excel_rfp, sheet_name="4G")
df = filtrar_erbs_validas(df)

col_sigla = find_col(df, "SIGLA_ERB_UF")
col_modelo = find_col(df, "MODELO_CONTROLADORA")

if not col_sigla or not col_modelo:
    raise Exception("Colunas essenciais nao encontradas no RFP")

# === MAPA ERB -> MODELO ===
sigla_modelo = {
    str(row[col_sigla]).strip(): str(row[col_modelo]).strip() if pd.notna(row[col_modelo]) else ""
    for _, row in df.iterrows()
    if pd.notna(row[col_sigla])
}

if not sigla_modelo:
    raise Exception("Nenhuma ERB encontrada no RFP")

# === LER IP ===
df_ip = pd.read_excel(excel_ip)

col_func = find_col(df_ip, "FUN")
col_vlan = find_col(df_ip, "VLAN")
col_ip = find_col(df_ip, "IP")
col_sigla_ip = find_col(df_ip, "SIGLA")
col_tec = find_col(df_ip, "TECNOLOGIA")
col_oper = find_col(df_ip, "OPER")
col_auto = find_col(df_ip, "AUTONEG")

if not col_func or not col_vlan or not col_ip or not col_sigla_ip:
    raise Exception("Colunas essenciais nao encontradas no IP.xlsx")

df_ip[col_vlan] = df_ip[col_vlan].astype(float)

# === FUNÇÕES POR ERB ===
def get_row_by_func(sigla, func, tecnologia=None):
    rows = df_ip[
        (df_ip[col_sigla_ip].astype(str).str.strip() == sigla) &
        (df_ip[col_func].astype(str).str.strip().str.upper() == func)
    ]

    if tecnologia and col_tec:
        rows = rows[df_ip.loc[rows.index, col_tec].astype(str).str.strip().str.upper() == tecnologia]

    if rows.empty:
        filtro = f" tecnologia {tecnologia}" if tecnologia else ""
        raise Exception(f"{sigla} -> '{func}'{filtro} nao encontrado")

    if len(rows) > 1:
        print(f"AVISO: {sigla} -> multiplos registros {func}, usando o primeiro")

    return rows.iloc[0]

def get_row_4g(sigla, func):
    if col_tec:
        return get_row_by_func(sigla, func, "4G")

    rows = df_ip[
        (df_ip[col_sigla_ip].astype(str).str.strip() == sigla) &
        (df_ip[col_func].astype(str).str.strip().str.upper() == func) &
        (df_ip[col_vlan] >= 3655)
    ]

    if rows.empty:
        raise Exception(f"{sigla} -> '{func}' sem VLAN 4G")

    if len(rows) > 1:
        print(f"AVISO: {sigla} -> multiplos registros {func}, usando o primeiro")

    return rows.iloc[0]

def get_row_oam(sigla):
    try:
        return get_row_4g(sigla, "MOBILE-ACCESS-MGM")
    except Exception:
        row = get_row_by_func(sigla, "MOBILE-ACCESS-MGM")
        print(f"AVISO: {sigla} -> MOBILE-ACCESS-MGM sem tecnologia 4G, usando linha disponivel no IP.xlsx")
        return row

def get_gateway(sigla, vlan):
    rows = df_ip[
        (df_ip[col_sigla_ip].astype(str).str.strip() == sigla) &
        (df_ip[col_func].astype(str).str.strip().str.upper() == "GATEWAY")
    ]

    match = rows[rows[col_vlan].astype(int) == int(vlan)]

    if match.empty:
        raise Exception(f"{sigla} -> Gateway nao encontrado VLAN {vlan}")

    return format_ip_gateway(match.iloc[0][col_ip])

# === LOOP ERBs ===
for sigla, modelo in sigla_modelo.items():

    print(f"\nProcessando {sigla} ({modelo})")

    try:
        # === DADOS POR ERB ===
        row_s1 = get_row_4g(sigla, "MOBILE-DATA")
        row_x2 = get_row_4g(sigla, "MOBILE-CONTROL")
        row_oam = get_row_oam(sigla)

        vlan_s1 = format_vlan(row_s1[col_vlan])
        vlan_x2 = format_vlan(row_x2[col_vlan])
        vlan_oam = format_vlan(row_oam[col_vlan])

        ip_s1 = format_ip(row_s1[col_ip])
        ip_x2 = format_ip(row_x2[col_ip])
        ip_oam = format_ip(row_oam[col_ip])

        gw_s1 = get_gateway(sigla, vlan_s1)
        gw_x2 = get_gateway(sigla, vlan_x2)
        gw_oam = get_gateway(sigla, vlan_oam)

        adm_mode = str(row_s1[col_oper]) if col_oper else "10G_FULL"
        auto_neg = format_bool(row_s1[col_auto]) if col_auto else "false"

        # === CONTROLADORA ===
        tn_idl = get_tn_idl(modelo)

        # === TEMPLATE ===
        template_file = template_6651 if "6651" in modelo else template_default

        with open(template_file, "r", encoding="utf-8") as f:
            xml = f.read()

        # === SIGLA ===
        xml = xml.replace("MHMS1_AM", sigla)
        xml = xml.replace("MCH31_MA", sigla)

        # === NTP MG ===
        if sigla.upper().endswith("_MG"):
            xml = replace_ntp_server_ips(xml, "187.100.235.238", "187.100.235.239")

        # === TN_IDL ===
        xml = re.sub(r"TN_IDL_[A-Z]", tn_idl, xml)

        # === PARÂMETROS ===
        xml = xml.replace(
            "<admOperatingMode>10G_FULL</admOperatingMode>",
            f"<admOperatingMode>{adm_mode}</admOperatingMode>"
        )

        xml = xml.replace(
            "<autoNegEnable>false</autoNegEnable>",
            f"<autoNegEnable>{auto_neg}</autoNegEnable>"
        )

        # === VLAN ===
        xml = xml.replace("<vlanId>3700</vlanId>", f"<vlanId>{vlan_s1}</vlanId>")
        xml = xml.replace("<vlanId>3695</vlanId>", f"<vlanId>{vlan_x2}</vlanId>")
        xml = xml.replace("<vlanId>3690</vlanId>", f"<vlanId>{vlan_oam}</vlanId>")

        # === IP / GATEWAY ===
        xml = replace_router_ips(xml, "LTE_S1", ip_s1, gw_s1)
        xml = replace_router_ips(xml, "LTE_X2", ip_x2, gw_x2)
        xml = replace_router_ips(xml, "OAM", ip_oam, gw_oam)

        # === SALVAR ===
        os.makedirs(sigla, exist_ok=True)

        pasta_4g = os.path.join(sigla, "4G")
        pasta_saida = pasta_4g if os.path.isdir(pasta_4g) else sigla
        caminho = os.path.join(pasta_saida, f"01_SiteBasic_{sigla}.xml")

        with open(caminho, "w", encoding="utf-8") as f:
            f.write(xml)

        print(f"OK: {caminho}")

    except Exception as e:
        print(f"ERRO {sigla}: {e}")

print("\nFINALIZADO COM SUCESSO")
