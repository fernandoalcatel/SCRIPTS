from validacao_erbs import filtrar_erbs_validas
from valores_inteiros import inteiro_texto
import os
import re

import pandas as pd


# =========================
# CONFIG
# =========================
arquivo_excel = "RFP_MASTER.xlsx"
aba = "5G"
template_path = "08_mmWave_NRCell_create_script.mos"
base_path = "."


df = pd.read_excel(arquivo_excel, sheet_name=aba)
df = filtrar_erbs_validas(df)

with open(template_path, "r", encoding="utf-8") as f:
    template = f.read()


def limpar_valor(valor):
    if pd.isna(valor):
        return ""
    return str(valor).strip()


def inteiro(valor):
    try:
        return int(float(valor))
    except Exception:
        return 0


def antenas_por_mimo(valor):
    mimo = inteiro(valor)
    if mimo > 4:
        return 0
    if mimo in (2, 4):
        return mimo
    return 0


def dividir_blocos_template(conteudo):
    blocos = re.findall(r"/////// RRU .*?(?=/////// RRU |\Z)", conteudo, flags=re.S)
    if not blocos:
        raise RuntimeError("Template sem blocos RRU/NRCell para processar")
    return blocos


def ordenar_grupo(grupo):
    colunas = ["[P]SETOR_FISICO", "[P]SETOR_LOGICO", "[P]SIGLA_LOGICA"]
    colunas_existentes = [col for col in colunas if col in grupo.columns]
    return grupo.sort_values(by=colunas_existentes, kind="stable")


def substituir_linha(texto, chave, valor):
    return re.sub(rf"(?m)^({re.escape(chave)}\s+).*$", rf"\g<1>{valor}", texto)


def aplicar_parametros_rach_alto(texto):
    texto = substituir_linha(texto, "rachPreambleFormat", 0)
    texto = re.sub(r"(?m)^tddUlDlPattern\s+.*\n?", "", texto)
    texto = re.sub(r"(?m)^tddSpecialSlotPattern\s+.*\n?", "", texto)
    parametros = (
        "rachPreambleFormat 0\n"
        "tddUlDlPattern 1\n"
        "tddSpecialSlotPattern 3"
    )
    return re.sub(r"(?m)^rachPreambleFormat\s+0$", parametros, texto, count=1)


def remover_criacao_air(texto):
    return re.sub(r"^/////// RRU .*?(?=////// NRSectorCarrier=)", "", texto, count=1, flags=re.S)


def aplicar_replace(bloco, row, site_mg=False):
    texto = bloco
    sigla_logica = limpar_valor(row.get("[P]SIGLA_LOGICA", ""))

    old_cell_match = re.search(r"NRSectorCarrier=([A-Za-z0-9_]+)", texto)
    if not old_cell_match:
        raise RuntimeError("Bloco do template sem NRSectorCarrier")
    old_cell = old_cell_match.group(1)

    rru = limpar_valor(row.get("RRU", ""))
    if rru:
        rru = inteiro_texto(rru, "RRU")
    if rru:
        texto = re.sub(
            r"FieldReplaceableUnit=AIR-[A-Za-z0-9_-]+",
            f"FieldReplaceableUnit=AIR-{rru}",
            texto,
        )
    else:
        print(f"AVISO: RRU vazio - SIGLA_LOGICA: {sigla_logica}")

    sector_equip = inteiro_texto(row.get("[SECTOR_EQUIP]", ""), "SECTOR_EQUIP")
    texto = re.sub(r"SectorEquipmentFunction=\d+", f"SectorEquipmentFunction={sector_equip}", texto)
    texto = texto.replace(old_cell, sigla_logica)

    texto = substituir_linha(texto, "arfcnDL", inteiro(row.get("[P]DL_EARFCN", 0)))
    texto = substituir_linha(texto, "arfcnUL", inteiro(row.get("[P]UL_EARFCN", 0)))
    texto = substituir_linha(texto, "bSChannelBwDL", inteiro(row.get("[P]BANDWIDTH", 0)))
    texto = substituir_linha(texto, "bSChannelBwUL", inteiro(row.get("[P]BANDWIDTH", 0)))
    texto = substituir_linha(
        texto,
        "configuredMaxTxPower",
        inteiro(row.get("[P]POTENCIA_SAIDA_TRANSMISSOR_W", 0)) * 1000,
    )
    qtd_antenas = antenas_por_mimo(row.get("[P]MIMO", 0))
    texto = substituir_linha(texto, "noOfRxAntennas", qtd_antenas)
    texto = substituir_linha(texto, "noOfTxAntennas", qtd_antenas)
    texto = substituir_linha(texto, "cellLocalId", inteiro(row.get("[P]CELL_ID", 0)))
    texto = substituir_linha(texto, "nRPCI", inteiro(row.get("[P]PCI", 0)))
    texto = substituir_linha(texto, "nRTAC", inteiro(row.get("[P]TAC", 0)))
    rach_root_sequence = inteiro(row.get("[P]ROOT_SEQUENCE", 0))
    texto = substituir_linha(texto, "rachRootSequence", rach_root_sequence)
    if site_mg or rach_root_sequence > 137:
        texto = aplicar_parametros_rach_alto(texto)
    texto = substituir_linha(texto, "subCarrierSpacing", inteiro(row.get("[P]SUBCARRIER_SPACING_KHZ", 0)))
    texto = substituir_linha(texto, "ssbSubCarrierSpacing", inteiro(row.get("[P]SUBCARRIER_SPACING_KHZ", 0)))
    texto = re.sub(r"mnc=\d+", f"mnc={inteiro(row.get('[P]MNC', 0))}", texto)

    if sigla_logica.upper().startswith("5U"):
        texto = remover_criacao_air(texto)

    return texto


blocos_template = dividir_blocos_template(template)
grupos = df.groupby("[P]SIGLA_ERB_UF")

for sigla_erb, grupo in grupos:
    sigla_erb = limpar_valor(sigla_erb)
    site_mg = sigla_erb.upper().endswith("_MG")
    grupo = ordenar_grupo(grupo)
    qtd_5u = grupo["[P]SIGLA_LOGICA"].apply(limpar_valor).str.upper().str.startswith("5U").sum()
    if qtd_5u:
        print(f"INFO: {sigla_erb} -> {qtd_5u} celula(s) 5U sem criacao de AIR/SEF")

    if len(grupo) > len(blocos_template):
        print(
            f"INFO: {sigla_erb} tem {len(grupo)} linhas; "
            f"reutilizando {len(blocos_template)} blocos do template"
        )

    blocos_saida = []
    for idx, (_, row) in enumerate(grupo.iterrows()):
        bloco_template = blocos_template[idx % len(blocos_template)]
        blocos_saida.append(aplicar_replace(bloco_template, row, site_mg))

    conteudo_final = "\n".join(blocos_saida).rstrip() + "\n"

    pasta_erb = os.path.join(base_path, sigla_erb)
    if not os.path.isdir(pasta_erb):
        print(f"ERRO: Pasta nao encontrada: {pasta_erb}")
        continue

    pasta_5g = os.path.join(pasta_erb, "5G")
    pasta_saida = pasta_5g if os.path.isdir(pasta_5g) else pasta_erb
    nome_arquivo = f"08_mmWave_NRCell_create_script{sigla_erb}.mos"
    caminho_saida = os.path.join(pasta_saida, nome_arquivo)

    with open(caminho_saida, "w", encoding="utf-8", newline="\n") as f:
        f.write(conteudo_final)

    print(f"Arquivo gerado: {caminho_saida}")

print("\nPROCESSAMENTO FINALIZADO")
