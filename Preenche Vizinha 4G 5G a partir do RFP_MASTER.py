from validacao_erbs import filtrar_erbs_validas
import pandas as pd
from openpyxl import load_workbook
import sys

# =========================
# Caminhos dos arquivos
# =========================
rfp_path = r'C:\SCRIPTS\RFP_MASTER.xlsx'
ativo_previsto_path = r'C:\python\ATIVO_PREVISTO\ATIVO_PREVISTO.xlsx'
ip_path = r'C:\SCRIPTS\IP.xlsx'
relacao_path = r'C:\python\RELATION_4G_5G\4G_5G.xlsx'

# =========================
# Função para ajustar colunas
# =========================
def ajustar_colunas(df):
    df.columns = df.columns.str.replace('[physicalLayerCellIdGroup]', 'physicalLayerCellIdGroup', regex=False)
    df.columns = df.columns.str.replace('[physicalLayerSubCellId]', 'physicalLayerSubCellId', regex=False)
    return df

def tem_dados_5g(df):
    colunas = ['[P]SIGLA_ERB_UF', '[P]SIGLA_LOGICA']
    if any(col not in df.columns for col in colunas):
        return False
    return not df[colunas].dropna(how='all').empty

def normalizar_label(valor):
    return str(valor).replace('\xa0', '').replace(' ', '')

# =========================
# 1. Copiar abas 4G e 5G
# =========================
print("Lendo arquivo RFP_MASTER...")

df_4g = pd.read_excel(rfp_path, sheet_name='4G')
df_4g = filtrar_erbs_validas(df_4g)
try:
    df_5g = pd.read_excel(rfp_path, sheet_name='5G')
    df_5g = filtrar_erbs_validas(df_5g)
except ValueError:
    df_5g = pd.DataFrame()

# Ajustar nomes das colunas
df_4g = ajustar_colunas(df_4g)
if not df_5g.empty:
    df_5g = ajustar_colunas(df_5g)

print("Copiando para ATIVO_PREVISTO...")

with pd.ExcelWriter(ativo_previsto_path, engine='openpyxl', mode='a', if_sheet_exists='replace') as writer:
    df_4g.to_excel(writer, sheet_name='4G_ATIVO_PREVISTO', index=False)
    if tem_dados_5g(df_5g):
        df_5g.to_excel(writer, sheet_name='5G_ATIVO_PREVISTO', index=False)

if not tem_dados_5g(df_5g):
    print("RFP_MASTER sem dados 5G validos. Aba 4G copiada; etapa 4G_5G ignorada.")
    sys.exit(0)

print("Abas 4G e 5G copiadas com sucesso.")

# =========================
# 2. Buscar IP e SIGLA
# =========================
print("Lendo arquivo IP...")

df_ip = pd.read_excel(ip_path)

filtro = df_ip[df_ip['LABEL'].apply(normalizar_label) == '5G_MOBILE-CONTROL_3645']

if filtro.empty:
    raise ValueError("LABEL '5G_MOBILE-CONTROL_3645' não encontrado!")

ip = filtro.iloc[0]['ENDEREÇO_IP']
sigla = filtro.iloc[0]['[P]SIGLA_ERB_UF']

# Remover /31 do IP
ip = str(ip).split('/')[0]

print(f"SIGLA encontrada: {sigla}")
print(f"IP tratado: {ip}")

# =========================
# 3. Inserir no 4G_5G.xlsx
# =========================
print("Atualizando arquivo 4G_5G...")

wb = load_workbook(relacao_path)
ws = wb.active  # Se quiser aba específica: wb['NomeDaAba']

# Encontrar última linha
last_row = ws.max_row + 1

ws[f'A{last_row}'] = sigla
ws[f'B{last_row}'] = ip

wb.save(relacao_path)

print("Dados inseridos com sucesso no 4G_5G.xlsx.")
print("Processo finalizado com sucesso 🚀")
