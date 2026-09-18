"""Celulas LTE FDD com AIR/Transceiver no padrao do template 5G local."""
from pathlib import Path
from decimal import Decimal
import re

import pandas as pd
from validacao_erbs import filtrar_erbs_validas
from valores_inteiros import inteiro_texto


BASE = Path(__file__).resolve().parent


def gerar(df, template_nr, template_fdd):
    # A AIR digital usa Transceiver diretamente, sem AntennaUnit/RfPort.
    hardware = template_nr.split("////// NRSectorCarrier=", 1)[0]
    hardware = hardware.replace("/////// RRU ", "/////// AIR ")
    radio, sef = hardware.split("////////////SEF", 1)
    sef = "////////////SEF" + sef
    cell = template_fdd[template_fdd.index("/////////SC"):]
    # Mesmo padrao do SectorCarrier do template LTE AIR existente.
    cell = re.sub(r"(?m)^(rfBranch(?:Rx|Tx)Ref) .*", r"\1 ", cell)
    outputs = {}
    for site, group in df.groupby("[P]SIGLA_ERB_UF"):
        parts, radios, sectors, cells = [], set(), {}, set()
        for _, row in group.iterrows():
            def number(col, default=None):
                value = row.get(col)
                if pd.isna(value) and default is not None:
                    value = default
                return inteiro_texto(value, col)

            name = str(row["[P]SIGLA_LOGICA"]).strip()
            if not name or name.lower() == "nan" or name in cells:
                raise ValueError(f"{site}: nome de celula vazio ou duplicado: {name}")
            cells.add(name)
            air = number("[RRU_POSITION]")
            sector = number("[SECTOR_EQUIP]")
            if sector in sectors and sectors[sector] != air:
                raise ValueError(f"{site}: setor {sector} associado a AIRs diferentes")
            replace_air = lambda text: re.sub(r"FieldReplaceableUnit=AIR-[\w-]+", f"FieldReplaceableUnit=AIR-{air}", text)
            if air not in radios:
                parts.append(replace_air(radio))
                radios.add(air)
            if sector not in sectors:
                parts.append(re.sub(r"SectorEquipmentFunction=\d+", f"SectorEquipmentFunction={sector}", replace_air(sef)))
                sectors[sector] = air
            text = cell.replace("ZHMS11", name).replace("SectorEquipmentFunction=13", f"SectorEquipmentFunction={sector}")
            values = {
                "configuredMaxTxPower": inteiro_texto(Decimal(str(row["[P]POTENCIA_SAIDA_TRANSMISSOR_W"])) * 1000, "potencia em mW"),
                "noOfRxAntennas": number("[P]MIMO"),
                "noOfTxAntennas": number("[P]MIMO"),
                "cellId": number("[P]CELL_ID"),
                "dlChannelBandwidth": str(int(number("[P]BANDWIDTH")) * 1000),
                "ulChannelBandwidth": str(int(number("[P]BANDWIDTH")) * 1000),
                "earfcndl": number("[P]DL_EARFCN"),
                "earfcnul": number("[P]UL_EARFCN"),
                "physicalLayerCellIdGroup": number("[physicalLayerCellIdGroup]"),
                "physicalLayerSubCellId": number("[physicalLayerSubCellId]"),
                "rachRootSequence": number("[P]ROOT_SEQUENCE", 198),
                "tac": number("[P]TAC"),
            }
            for key, value in values.items():
                text = re.sub(rf"(?m)^{key}\s+[^\n]*", f"{key} {value}", text)
            parts.append(f"\n/////// {name} ///////\n{text}")
        outputs[site] = "\n".join(parts).rstrip() + "\n"
    return outputs


def main():
    df = pd.read_excel(BASE / "RFP_MASTER.xlsx", sheet_name="4G")
    df.columns = df.columns.astype(str).str.strip()
    df = filtrar_erbs_validas(df)
    outputs = gerar(df, (BASE / "08_mmWave_NRCell_create_script.mos").read_text(encoding="utf-8"),
                    (BASE / "4G_CELL_MIMO_2_2.txt").read_text(encoding="utf-8"))
    # Valida todas as linhas antes de gravar; nao publica arquivos parciais.
    for site, text in outputs.items():
        folder = BASE / site
        folder.mkdir(exist_ok=True)
        path = folder / f"08_Cell_create_script_{site}.mos"
        path.write_text(text, encoding="utf-8")
        print(f"AIR digital: {path} ({text.count('crn ENodeBFunction=1,EUtranCellFDD=')} celulas)")


if __name__ == "__main__":
    main()
