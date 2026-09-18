"""AIR/SEF/SectorCarrier do TDD e somente o bloco CELL do FDD."""
from pathlib import Path
import re

import pandas as pd
from validacao_erbs import filtrar_erbs_validas
from valores_inteiros import inteiro_texto
from rfport_1800 import herdar_rfport_c1800


BASE = Path(__file__).resolve().parent

# Padrao dos nomes digitais: *5x = LEFT, *6x = MIDDLE, *7x = RIGHT.
# x e o ultimo digito da celula; a posicao vem do penultimo digito.
# Nao depende da ordem da planilha, CELL_ID ou numeracao de SECTOR_EQUIP.
POSICAO_POR_DIGITO = {"5": "LEFT", "6": "MIDDLE", "7": "RIGHT"}
TIPO_POR_POSICAO = {"LEFT": 3, "MIDDLE": 5, "RIGHT": 4}


def gerar_sector_carrier_types(group):
    nomes = group['[P]SIGLA_LOGICA'].astype(str).str.strip()
    if nomes.duplicated().any():
        raise ValueError("SIGLA_LOGICA duplicada ao gerar sectorCarrierType")
    comandos = []
    for nome in sorted(nomes):
        match = re.fullmatch(r"[A-Za-z0-9_]+([567])([0-9])", nome)
        if not match:
            raise ValueError(
                f"{nome}: sectorCarrierType sem regra; esperado penultimo digito 5, 6 ou 7"
            )
        posicao = POSICAO_POR_DIGITO[match.group(1)]
        tipo = TIPO_POR_POSICAO[posicao]
        comandos.append(f"set SectorCarrier={nome} sectorCarrierType {tipo}")
    return "\n".join(comandos) + "\n"


def gerar_bloco(row, template_tdd, template_fdd):
    # Preserva integralmente a estrutura anterior a CELL do template TDD.
    prefix = template_tdd.split("///CellTDD", 1)[0]
    # O fluxo digital nao configura quantidades de antenas no SectorCarrier.
    prefix = re.sub(r"(?m)^[ \t]*noOf(?:Rx|Tx)Antennas\b[^\n]*\n?", "", prefix)
    cell = template_fdd[template_fdd.index("///CellFDD"):]
    name = str(row["[P]SIGLA_LOGICA"]).strip()
    prefix = prefix.replace("FieldReplaceableUnit=AIR-1", f"FieldReplaceableUnit=AIR-{inteiro_texto(row['[RRU_POSITION]'])}")
    prefix = prefix.replace("SectorEquipmentFunction=1", f"SectorEquipmentFunction={inteiro_texto(row['[SECTOR_EQUIP]'])}")
    prefix = prefix.replace("SectorCarrier=OCRN11", f"SectorCarrier={name}")
    prefix = prefix.replace("configuredMaxTxPower 50000", f"configuredMaxTxPower {int(row['[P]POTENCIA_SAIDA_TRANSMISSOR_W']) * 1000}")
    cell = cell.replace("ZHMS11", name)

    def numero(coluna, default=None):
        valor = row.get(coluna)
        if pd.isna(valor):
            if default is None:
                raise ValueError(f"{name}: campo vazio: {coluna}")
            valor = default
        return int(float(valor))

    # Mesmos campos, unidades e default RACH de 08_Cell_create_script.py.
    parametros = {
        "cellId": numero("[P]CELL_ID"),
        "dlChannelBandwidth": numero("[P]BANDWIDTH") * 1000,
        "ulChannelBandwidth": numero("[P]BANDWIDTH") * 1000,
        "earfcndl": numero("[P]DL_EARFCN"),
        "earfcnul": numero("[P]UL_EARFCN"),
        "physicalLayerCellIdGroup": numero("[physicalLayerCellIdGroup]"),
        "physicalLayerSubCellId": numero("[physicalLayerSubCellId]"),
        "rachRootSequence": numero("[P]ROOT_SEQUENCE", 198),
        "tac": numero("[P]TAC"),
    }
    for chave, valor in parametros.items():
        cell, count = re.subn(rf"(?m)^{chave}[^\S\n]+[^\n]*", f"{chave} {valor}", cell)
        if count != 1:
            raise ValueError(f"Template CELL FDD: esperado um parametro {chave}")
    return prefix + cell


def main():
    df = filtrar_erbs_validas(pd.read_excel(BASE / "RFP_MASTER.xlsx", sheet_name="4G"))
    df = herdar_rfport_c1800(df)
    tdd = (BASE / "08_Cell_air_radio_TDD.mos").read_text(encoding="utf-8")
    fdd = (BASE / "4G_CELL_MIMO_2_2.txt").read_text(encoding="utf-8")
    outputs = {}
    for site, group in df.groupby("[P]SIGLA_ERB_UF"):
        outputs[site] = "\n\n".join(gerar_bloco(row, tdd, fdd) for _, row in group.iterrows())
        outputs[site] = outputs[site].rstrip() + "\n\n" + gerar_sector_carrier_types(group)
    for site, text in outputs.items():
        folder = BASE / site
        folder.mkdir(exist_ok=True)
        path = folder / f"08_Cell_air_radio_digital_{site}.mos"
        path.write_text(text, encoding="utf-8")
        print(f"Gerado: {path}")


if __name__ == "__main__":
    main()
