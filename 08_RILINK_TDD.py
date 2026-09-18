from validacao_erbs import filtrar_erbs_validas
from valores_inteiros import inteiro_texto
import pandas as pd
import os

# =========================
# CONFIG
# =========================
excel_path = "RFP_MASTER.xlsx"
sheet_name = "4G"
template_path = "08_RILINK_TDD.mos"

# =========================
# LEITURA
# =========================
df = pd.read_excel(excel_path, sheet_name=sheet_name)
df = filtrar_erbs_validas(df)

# 🔥 remove duplicidade de RILINK
df = df.drop_duplicates(subset=["[P]SIGLA_ERB_UF", "[RRU_POSITION]", "[RIPORT]"])

# Ler template
with open(template_path, "r", encoding="utf-8") as f:
    template = f.read()

# =========================
# PROCESSAMENTO POR ERB
# =========================
total_arquivos = 0

for sigla, grupo in df.groupby("[P]SIGLA_ERB_UF"):

    try:
        sigla = str(sigla).strip()

        if not sigla or sigla.lower() == "nan":
            continue

        folder = os.path.join(".", sigla)
        os.makedirs(folder, exist_ok=True)

        file_name = f"08_RILINK_TDD_{sigla}.mos"
        output_path = os.path.join(folder, file_name)

        output_final = ""
        rilinks_gerados = set()

        # =========================
        # LOOP RILINKS
        # =========================
        for _, row in grupo.iterrows():

            rru = inteiro_texto(row["[RRU_POSITION]"], "RRU_POSITION")
            riport = str(row["[RIPORT]"]).strip()

            chave = (rru, riport)

            if chave in rilinks_gerados:
                continue

            rilinks_gerados.add(chave)

            bloco = template

            # 🔁 substituições
            bloco = bloco.replace("Rilink 1", f"Rilink {rru}")
            bloco = bloco.replace("RiLink=1", f"RiLink={rru}")
            bloco = bloco.replace("RiPort=A", f"RiPort={riport}")
            bloco = bloco.replace("AIR-1", f"AIR-{rru}")

            # 🚫 remover comandos globais duplicados
            bloco = bloco.replace("confb+", "")
            bloco = bloco.replace("confb-", "")
            bloco = bloco.replace("gs+", "")
            bloco = bloco.replace("gs-", "")

            output_final += bloco.strip() + "\n\n"

        # =========================
        # ENVOLVER COMANDOS GLOBAIS
        # =========================
        output_final = f"confb+\ngs+\n\n{output_final}gs-\nconfb-"

        # =========================
        # SALVAR (SOBRESCREVE)
        # =========================
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(output_final)

        print(f"[OK - UPDATED] {output_path} | RILINKs: {len(rilinks_gerados)}")
        total_arquivos += 1

    except Exception as e:
        print(f"[ERRO] ERB {sigla}: {e}")

# =========================
# RESUMO
# =========================
print("\n==============================")
print(f"Arquivos gerados/atualizados: {total_arquivos}")
print("==============================")