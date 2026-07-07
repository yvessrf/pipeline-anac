# main.py
import time
from src.ingestion import download_vra_data
from src.transformation import transform_bronze_to_silver
from src.modeling import load_silver_to_gold

def run_pipeline(year: int, month: int):
    print("==================================================")
    print(f"INICIANDO PIPELINE DE DADOS ANAC: {year}/{month:02d}")
    print("==================================================")
    start_time = time.time()
    
    # Passo 1: Ingestão (Bronze)
    print("\n[PASSO 1/3] Executando Ingestão...")
    bronze_path = download_vra_data(year, month)
    
    if not bronze_path:
        print("Pipeline abortado: Falha na ingestão dos dados brutos.")
        return

    # Passo 2: Transformação (Silver)
    print("\n[PASSO 2/3] Executando Transformação e Limpeza...")
    transform_bronze_to_silver(year, month)
    
    # Passo 3: Modelagem e Carga (Gold)
    print("\n[PASSO 3/3] Executando Carga no Data Warehouse (PostgreSQL)...")
    load_silver_to_gold(year, month)
    
    end_time = time.time()
    execution_time = end_time - start_time
    print("==================================================")
    print(f"PIPELINE CONCLUÍDO COM SUCESSO EM {execution_time:.2f} SEGUNDOS!")
    print("==================================================")

if __name__ == "__main__":
    run_pipeline(year=2026, month=1)