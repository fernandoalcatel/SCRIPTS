from validacao_erbs import filtrar_erbs_validas
from valores_inteiros import inteiro_texto
from rfport_1800 import herdar_rfport_c1800
import pandas as pd
import os
import re

# ===== caminhos =====
excel_path = "RFP_MASTER.xlsx"

# ===== carregar templates =====
with open("4G_CELL_MIMO_2_2.txt", "r", encoding="utf-8") as f:
    template_2x2 = f.read()

with open("4G_CELL_MIMO_4_4.txt", "r", encoding="utf-8") as f:
    template_4x4 = f.read()

with open("4G_CELL_RFPORT_C_D.txt", "r", encoding="utf-8") as f:
    template_cd = f.read()

# ===== ler abas =====
df_4g = pd.read_excel(excel_path, sheet_name="4G")
df_4g = filtrar_erbs_validas(df_4g)
df_rf = pd.read_excel(excel_path, sheet_name="RF PORT")

# ===== limpar colunas =====
def limpar(df):
    df.columns = (
        df.columns.astype(str)
        .str.strip()
        .str.replace('\n', '')
        .str.replace('\r', '')
    )
    return df

df_4g = limpar(df_4g)
df_4g = herdar_rfport_c1800(df_4g)
df_rf = limpar(df_rf)

# Linhas sem AntennaUnit na aba RF PORT sao registros auxiliares/multicast.
# Se entrarem no merge, duplicam setores e quebram as conversoes numericas.
df_rf_cell = df_rf[df_rf['[AntennaUnit]'].notna()].copy()

# ===== merge =====
df = df_4g.merge(
    df_rf_cell,
    left_on='[SECTOR_EQUIP]',
    right_on='SECTOR EQUIPMENT',
    how='left'
)

# ===== debug básico =====
print("📊 DF shape:", df.shape)
print("📌 Colunas:", df.columns.tolist())

# ===== função normalizar RFPORT =====
def normalizar_rfport(valor):
    if pd.isna(valor):
        return set()

    valor = str(valor).upper()
    portas = re.findall(r'[ABCD]', valor)
    return set(portas)

def inteiro(row, coluna, default=None):
    valor = row.get(coluna)

    if pd.isna(valor):
        if default is not None:
            return default
        raise ValueError(f"campo vazio: {coluna}")

    return int(float(valor))

# ===== validação coluna ERB =====
if '[P]SIGLA_ERB_UF' not in df.columns:
    raise ValueError("❌ Coluna [P]SIGLA_ERB_UF não encontrada no dataframe!")

# ===== AGRUPAR POR ERB =====
for sigla_erb_uf, df_erb in df.groupby('[P]SIGLA_ERB_UF'):

    print(f"\n🚀 Processando ERB: {sigla_erb_uf}")

    conteudo_final = ""

    # ===== loop setores =====
    for i, row in df_erb.iterrows():

        try:
            # ===== valores =====
            rru = f"RRU-{inteiro(row, '[RRU_POSITION]')}"
            sector = inteiro_texto(row['[SECTOR_EQUIP]'], 'SECTOR_EQUIP')
            sigla_logica = str(row.get('[P]SIGLA_LOGICA', 'SEM_NOME')).strip()

            antenna_unit = str(inteiro(row, '[AntennaUnit]'))

            potencia = inteiro(row, '[P]POTENCIA_SAIDA_TRANSMISSOR_W') * 1000
            mimo = inteiro(row, '[P]MIMO')
            bandwidth = inteiro(row, '[P]BANDWIDTH') * 1000

            cell_id = inteiro(row, '[P]CELL_ID')
            dl_earfcn = inteiro(row, '[P]DL_EARFCN')
            ul_earfcn = inteiro(row, '[P]UL_EARFCN')
            tac = inteiro(row, '[P]TAC')

            pci_group = inteiro(row, '[physicalLayerCellIdGroup]')
            pci_sub = inteiro(row, '[physicalLayerSubCellId]')

            rach_root_sequence = inteiro(row, '[P]ROOT_SEQUENCE', default=198)

            # ===== RFPORT =====
            rf_set = normalizar_rfport(row.get('[RFPORT]', ''))

            if rf_set == {'A', 'B'}:
                template = template_2x2
            elif rf_set == {'C', 'D'}:
                template = template_cd
            elif rf_set == {'A', 'B', 'C', 'D'}:
                template = template_4x4
            else:
                print(f"⚠️ RFPORT inválido linha {i}: {rf_set}")
                template = template_2x2

            # ===== aplicar template =====
            texto = template.replace("RRU-25", rru)

            texto = texto.replace("AntennaUnitGroup=13", f"AntennaUnitGroup={sector}")
            texto = texto.replace("AntennaUnit=5", f"AntennaUnit={antenna_unit}")
            texto = texto.replace("RfBranch=13-", f"RfBranch={sector}-")
            texto = texto.replace("SectorEquipmentFunction=13", f"SectorEquipmentFunction={sector}")

            texto = texto.replace("SectorCarrier=ZHMS11", f"SectorCarrier={sigla_logica}")
            texto = texto.replace("EUtranCellFDD=ZHMS11", f"EUtranCellFDD={sigla_logica}")
            texto = texto.replace("userLabel ZHMS11", f"userLabel {sigla_logica}")

            texto = texto.replace("configuredMaxTxPower 80000", f"configuredMaxTxPower {potencia}")
            texto = texto.replace("noOfRxAntennas 2", f"noOfRxAntennas {mimo}")
            texto = texto.replace("noOfTxAntennas 2", f"noOfTxAntennas {mimo}")

            texto = texto.replace("cellId 51", f"cellId {cell_id}")
            texto = texto.replace("dlChannelBandwidth 10000", f"dlChannelBandwidth {bandwidth}")
            texto = texto.replace("ulChannelBandwidth 10000", f"ulChannelBandwidth {bandwidth}")

            texto = texto.replace("earfcndl 9510", f"earfcndl {dl_earfcn}")
            texto = texto.replace("earfcnul 27510", f"earfcnul {ul_earfcn}")

            texto = texto.replace("physicalLayerCellIdGroup 66", f"physicalLayerCellIdGroup {pci_group}")
            texto = texto.replace("physicalLayerSubCellId 0", f"physicalLayerSubCellId {pci_sub}")

            texto = texto.replace("tac 52292", f"tac {tac}")

            # ===== RACH =====
            texto = re.sub(
                r"rachRootSequence\s+\d+",
                f"rachRootSequence {rach_root_sequence}",
                texto
            )

            # ===== título =====
            conteudo_final += f"\n\n/////// {sigla_logica} ///////\n"
            conteudo_final += texto

        except Exception as e:
            print(f"❌ Erro linha {i}: {e}")

    # ===== salvar =====
    pasta = str(sigla_erb_uf)

    os.makedirs(pasta, exist_ok=True)

    caminho = os.path.join(pasta, f"08_Cell_create_script_{sigla_erb_uf}.mos")

    with open(caminho, "w", encoding="utf-8") as f:
        f.write(conteudo_final)

    print(f"✅ Arquivo gerado: {caminho}")
