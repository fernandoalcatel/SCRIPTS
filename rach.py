from validacao_erbs import filtrar_erbs_validas
from valores_inteiros import inteiro_texto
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
df_rf = limpar(df_rf)

# ===== merge =====
df = df_4g.merge(
    df_rf,
    left_on='[SECTOR_EQUIP]',
    right_on='SECTOR EQUIPMENT',
    how='left'
)

# ===== nome da ERB =====
sigla_erb_uf = str(df.iloc[0]['[P]SIGLA_ERB_UF'])

conteudo_final = ""

# ===== função normalizar RFPORT =====
def normalizar_rfport(valor):
    if pd.isna(valor):
        return set()

    valor = str(valor).upper()
    portas = re.findall(r'[ABCD]', valor)
    return set(portas)

# ===== loop setores =====
for i, row in df.iterrows():

    try:
        # ===== valores =====
        rru = f"RRU-{int(float(row['[RRU_POSITION]']))}"
        sector = inteiro_texto(row['[SECTOR_EQUIP]'], 'SECTOR_EQUIP')
        sigla_logica = str(row.get('[P]SIGLA_LOGICA', 'SEM_NOME')).strip()

        antenna_unit = str(int(float(row['[AntennaUnit]'])))

        potencia = int(float(row['[P]POTENCIA_SAIDA_TRANSMISSOR_W'])) * 1000
        mimo = int(float(row['[P]MIMO']))
        bandwidth = int(float(row['[P]BANDWIDTH'])) * 1000

        cell_id = int(float(row['[P]CELL_ID']))
        dl_earfcn = int(float(row['[P]DL_EARFCN']))
        ul_earfcn = int(float(row['[P]UL_EARFCN']))
        tac = int(float(row['[P]TAC']))

        pci_group = int(float(row['[physicalLayerCellIdGroup]']))
        pci_sub = int(float(row['[physicalLayerSubCellId]']))

        # ===== NOVO CAMPO =====
        rach_root_sequence = row.get('[P]ROOT_SEQUENCE', 198)
        rach_root_sequence = int(float(rach_root_sequence)) if pd.notna(rach_root_sequence) else 198

        # ===== REGRA RFPORT =====
        rf_set = normalizar_rfport(row.get('[RFPORT]', ''))

        if rf_set == {'A', 'B'}:
            template = template_2x2

        elif rf_set == {'C', 'D'}:
            template = template_cd

        elif rf_set == {'A', 'B', 'C', 'D'}:
            template = template_4x4

        else:
            print(f"⚠️ RFPORT inválido na linha {i}: {rf_set}")
            template = template_2x2

        # ===== aplicar template =====
        texto = template.replace("RRU-25", rru)

        # ===== substituições =====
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

        # ===== RACH ROOT SEQUENCE (ROBUSTO) =====
        texto = re.sub(
            r"rachRootSequence\s+\d+",
            f"rachRootSequence {rach_root_sequence}",
            texto
        )

        # ===== TÍTULO =====
        conteudo_final += f"\n\n/////// {sigla_logica} ///////\n"
        conteudo_final += texto

    except Exception as e:
        print(f"❌ Erro na linha {i}: {e}")

# ===== salvar =====
pasta = sigla_erb_uf

if not os.path.isdir(pasta):
    print(f"⚠️ Pasta não encontrada: {pasta}")
else:
    caminho = os.path.join(pasta, f"08_Cell_create_script{sigla_erb_uf}.mos")

    with open(caminho, "w", encoding="utf-8") as f:
        f.write(conteudo_final)

    print(f"✅ Script gerado: {caminho}")