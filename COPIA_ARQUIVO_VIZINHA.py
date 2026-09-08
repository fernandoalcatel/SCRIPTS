import os
import shutil

origem = r"C:\python\AGREGADOR_RELATION"
destino_base = r"C:\SCRIPTS"

for arquivo in os.listdir(origem):
    if arquivo.endswith(".mos"):
        caminho_arquivo = os.path.join(origem, arquivo)
        
        # Nome da pasta principal (sem extensão)
        nome_pasta = os.path.splitext(arquivo)[0]
        
        # Caminho final com RELATION
        pasta_destino = os.path.join(destino_base, nome_pasta, "RELATION")
        
        # Cria toda a estrutura (MBG71_PA\RELATION)
        os.makedirs(pasta_destino, exist_ok=True)
        
        # Caminho final do arquivo
        destino_arquivo = os.path.join(pasta_destino, arquivo)
        
        # Copia o arquivo
        shutil.copy2(caminho_arquivo, destino_arquivo)
        
        print(f"Copiado: {arquivo} → {destino_arquivo}")

print("Processo concluído.")