import os
import pandas as pd

#Configurações de caminhos
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BRONZE_DIR = os.path.join(BASE_DIR, "data", "bronze")
SILVER_DIR = os.path.join(BASE_DIR, "data", "silver", "vra")

def transform_bronze_to_silver(year: int, month: int):
    month_str = f"{month:02d}"
    input_filename = f"vra_{year}_{month_str}.csv"
    input_path = os.path.join(BRONZE_DIR, input_filename)
    
    output_filename = f"vra_{year}_{month_str}.parquet"
    output_path = os.path.join(SILVER_DIR, output_filename)
    
    if not os.path.exists(input_path):
        print(f"Arquivo original não encontrado em: {input_path}")
        return
    
    print(f"Transformando dados: {input_filename} -> Camada Silver")
    
    # 1. Leitura forçando UTF-8 para evitar caracteres corrompidos e pulando os metadados
    try:
        # Lemos sem especificar o engine para ele usar o C parser mais rápido
        df = pd.read_csv(input_path, sep=";", encoding="utf-8", skiprows=1)
    except Exception as e:
        print(f"Falha ao ler com UTF-8, tentando variantes. Erro: {e}")
        df = pd.read_csv(input_path, sep=";", encoding="latin1", skiprows=1)

    # 2. Dicionário de mapeamento adaptável (cobre o nome limpo e o corrompido se houver)
    rename_mapping = {
        'ICAO Empresa AÃ©rea': 'id_companhia',
        'ICAO Empresa Aérea': 'id_companhia',
        'NÃºmero Voo': 'numero_voo',
        'Número Voo': 'numero_voo',
        'CÃ³digo AutorizaÃ§Ã£o (DI)': 'codigo_autorizacao',
        'Código Autorização (DI)': 'codigo_autorizacao',
        'ICAO AerÃ³dromo Origem': 'id_aeroporto_origem',
        'ICAO Aeródromo Origem': 'id_aeroporto_origem',
        'ICAO AerÃ³dromo Destino': 'id_aeroporto_destino',
        'ICAO Aeródromo Destino': 'id_aeroporto_destino',
        'Partida Prevista': 'data_partida_prevista',
        'Partida Real': 'data_partida_real',
        'Chegada Prevista': 'data_chegada_prevista',
        'Chegada Real': 'data_chegada_real',
        'SituaÃ§Ã£o Voo': 'status_voo',
        'Situação Voo': 'status_voo'
    }
    
    # Aplica o mapeamento de colunas
    df.rename(columns=rename_mapping, inplace=True)
    
    # 🔥 SOLUÇÃO: Remove qualquer coluna duplicada que tenha surgido do mapeamento duplo
    df = df.loc[:, ~df.columns.duplicated()]
    
    # Filtra mantendo apenas as colunas que de fato nos interessam e existem no df
    columns_to_keep = [col for col in set(rename_mapping.values()) if col in df.columns]
    df = df[columns_to_keep]

    # Validação de segurança
    if 'status_voo' not in df.columns:
        print("Erro crítico: A coluna 'status_voo' não foi encontrada após o mapeamento.")
        return

   # 3. Conversão de Tipos e Padronização de Datas (Automática e Resiliente)
    date_columns = ['data_partida_prevista', 'data_partida_real', 'data_chegada_prevista', 'data_chegada_real']
    for col in date_columns:
        if col in df.columns:
            # Ao remover o 'format' e usar 'format="mixed"', o Pandas adivinha o padrão linha por linha
            df[col] = pd.to_datetime(df[col], format="mixed", errors='coerce')

    # 4. Cálculo de Métricas Engenheiradas
    if 'data_partida_real' in df.columns and 'data_partida_prevista' in df.columns:
        df['atraso_partida_minutos'] = (df['data_partida_real'] - df['data_partida_prevista']).dt.total_seconds() / 60
        df['atraso_partida_minutos'] = df['atraso_partida_minutos'].fillna(0).astype(int)

    if 'data_chegada_real' in df.columns and 'data_chegada_prevista' in df.columns:
        df['atraso_chegada_minutos'] = (df['data_chegada_real'] - df['data_chegada_prevista']).dt.total_seconds() / 60
        df['atraso_chegada_minutos'] = df['atraso_chegada_minutos'].fillna(0).astype(int)

    # 5. Limpeza de strings (Agora garantido que é uma Series única!)
    df['status_voo'] = df['status_voo'].astype(str).str.strip().str.upper()
        
    df.drop_duplicates(inplace=True)

    # 6. Salvar em formato Parquet na camada Silver
    os.makedirs(SILVER_DIR, exist_ok=True)
    df.to_parquet(output_path, index=False, compression="snappy")
    
    print(f"✅ Camada Silver atualizada! {len(df)} registros processados e salvos em: {output_path}")
    
if __name__ == "__main__":
    print(f"Iniciando pipeline de Transformação (Camada Silver)...")
    # Executa a transformação para o arquivo de teste que "baixamos"
    transform_bronze_to_silver(year=2026, month=1)
    