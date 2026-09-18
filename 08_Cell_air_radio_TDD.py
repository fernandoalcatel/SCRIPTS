from validacao_erbs import filtrar_erbs_validas
from valores_inteiros import inteiro_texto
import os
import pandas as pd

# =========================
# CONFIG
# =========================
excel_file = "RFP_MASTER.xlsx"
template_file = "08_Cell_air_radio_TDD.mos"
sheet_name = "4G"

# =========================
# LOAD EXCEL
# =========================

df = pd.read_excel(excel_file, sheet_name=sheet_name)
df = filtrar_erbs_validas(df)

# =========================
# LOAD TEMPLATE (INTACTO)
# =========================

with open(template_file, "r", encoding="utf-8") as f:
    template = f.read()

# =========================
# AGRUPAR POR SITE
# =========================

grouped = df.groupby("[P]SIGLA_ERB_UF")

for sigla, group in grouped:

    sigla = str(sigla).strip()

    if not sigla or sigla.lower() == "nan":
        continue

    print(f"Gerando: {sigla}")

    os.makedirs(sigla, exist_ok=True)

    output_file = os.path.join(
        sigla,
        f"08_Cell_air_radio_TDD_{sigla}.mos"
    )

    mos_final = ""

    # =========================
    # LOOP LINHAS (1 LINHA = 1 BLOCO)
    # =========================

    for _, row in group.iterrows():

        mos = template

        # =========================
        # SUBSTITUIÇÕES DIRETAS
        # =========================

        mos = mos.replace(
            "FieldReplaceableUnit=AIR-1",
            f"FieldReplaceableUnit=AIR-{inteiro_texto(row['[RRU_POSITION]'], '[RRU_POSITION]')}"
        )

        mos = mos.replace(
            "SectorEquipmentFunction=1",
            f"SectorEquipmentFunction={inteiro_texto(row['[SECTOR_EQUIP]'], '[SECTOR_EQUIP]')}"
        )

        mos = mos.replace(
            "SectorCarrier=OCRN11",
            f"SectorCarrier={row['[P]SIGLA_LOGICA']}"
        )

        mos = mos.replace(
            "EUtranCellTDD=OCRN11",
            f"EUtranCellTDD={row['[P]SIGLA_LOGICA']}"
        )

        mos = mos.replace(
            "userLabel OCRN11",
            f"userLabel {row['[P]SIGLA_LOGICA']}"
        )

        mos = mos.replace(
            "cellId 81",
            f"cellId {inteiro_texto(row['[P]CELL_ID'], '[P]CELL_ID')}"
        )

        mos = mos.replace(
            "earfcn 39450",
            f"earfcn {inteiro_texto(row['[P]DL_EARFCN'], '[P]DL_EARFCN')}"
        )

        mos = mos.replace(
            "physicalLayerCellIdGroup 144",
            f"physicalLayerCellIdGroup {inteiro_texto(row['[physicalLayerCellIdGroup]'], '[physicalLayerCellIdGroup]')}"
        )

        mos = mos.replace(
            "physicalLayerSubCellId 0",
            f"physicalLayerSubCellId {inteiro_texto(row['[physicalLayerSubCellId]'], '[physicalLayerSubCellId]')}"
        )

        mos = mos.replace(
            "rachRootSequence 432",
            f"rachRootSequence {inteiro_texto(row['[P]ROOT_SEQUENCE'], '[P]ROOT_SEQUENCE')}"
        )

        mos = mos.replace(
            "tac 60391",
            f"tac {int(row['[P]TAC'])}"
        )

        mos = mos.replace(
            "configuredMaxTxPower 50000",
            f"configuredMaxTxPower {int(row['[P]POTENCIA_SAIDA_TRANSMISSOR_W']) * 1000}"
        )

        mos = mos.replace(
            "channelBandwidth 20000",
            f"channelBandwidth {int(row['[P]BANDWIDTH']) * 1000}"
        )

        # =========================
        # NOVA REGRA MNC
        # =========================

        mos = mos.replace(
            "mnc=11",
            f"mnc={inteiro_texto(row['[P]MNC'], '[P]MNC')}"
        )

        # =========================
        # CONCATENA BLOCO
        # =========================

        mos_final += "\n\n" + mos

    # =========================
    # SAVE
    # =========================

    with open(output_file, "w", encoding="utf-8") as f:
        f.write(mos_final)

    print(f"OK: {output_file}")

print("\nFINALIZADO")
