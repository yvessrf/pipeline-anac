import os
from dotenv import load_dotenv
import pandas as pd
from sqlalchemy import create_engine, text

load_dotenv()

# Configurações de caminhos
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SILVER_DIR = os.path.join(BASE_DIR, "data", "silver", "vra")



def get_db_engine():
    """Cria e retorna o motor de conexão do SQLAlchemy."""
    user = os.getenv("DB_USER")
    password = os.getenv("DB_PASSWORD")
    host = os.getenv("DB_HOST")
    port = os.getenv("DB_PORT")
    database = os.getenv("DB_NAME")
    DATABASE_URL = f"postgresql://{user}:{password}@{host}:{port}/{database}"
    return create_engine(DATABASE_URL)

def populate_dim_tempo(engine, series_datas):
    """
    Popula a dimensão tempo garantindo resiliência contra chaves duplicadas.
    """
    # Garante que temos uma série de datas limpa e sem duplicatas locais
    datas_linhas = pd.to_datetime(series_datas).dt.date.dropna().unique()
    
    if len(datas_linhas) == 0:
        return

    # 1. Busca quais datas já existem no banco de dados para não duplicar
    try:
        datas_existentes = pd.read_sql("SELECT data FROM dim_tempo", engine)['data'].tolist()
        # Converte para o tipo date do python para bater o mapeamento
        datas_existentes = [pd.to_datetime(d).date() for d in datas_existentes]
    except Exception:
        # Se a tabela ainda não existir na primeira execução, começamos do zero
        datas_existentes = []

    # 2. Filtra mantendo apenas as datas inéditas
    datas_novas = [d for d in datas_linhas if d not in datas_existentes]

    if not datas_novas:
        print("Dimensão Tempo: Nenhuma data nova para inserir.")
        return

    # 3. Cria o DataFrame estruturado para as datas novas
    df_tempo = pd.DataFrame({'data': datas_novas})
    df_tempo['data'] = pd.to_datetime(df_tempo['data'])
    
    df_tempo['ano'] = df_tempo['data'].dt.year
    df_tempo['mes'] = df_tempo['data'].dt.month
    df_tempo['dia'] = df_tempo['data'].dt.day
    df_tempo['dia_da_semana'] = df_tempo['data'].dt.dayofweek + 1
    df_tempo['trimestre'] = df_tempo['data'].dt.quarter

    # Converte de volta para date simples antes de commitar no postgres
    df_tempo['data'] = df_tempo['data'].dt.date

    # 4. Insere de fato na Gold apenas o delta mapeado
    df_tempo.to_sql("dim_tempo", engine, if_exists="append", index=False)
    print(f"Dimensão Tempo atualizada com sucesso! {len(df_tempo)} novas datas adicionadas.")

def load_silver_to_gold(year: int, month: int):
    """
    Lê a camada Silver, extrai/popula dimensões auxiliares 
    e carrega a tabela Fato no Data Warehouse.
    """
    month_str = f"{month:02d}"
    input_filename = f"vra_{year}_{month_str}.parquet"
    input_path = os.path.join(SILVER_DIR, input_filename)
    
    if not os.path.exists(input_path):
        print(f"Arquivo Silver não encontrado em: {input_path}")
        return
        
    print(f"Carregando dados na Gold (PostgreSQL) para {year}/{month_str}...")
    df = pd.read_parquet(input_path)
    
    engine = get_db_engine()
    
    # -------------------------------------------------------------
    # 1. POPULAR DIMENSÕES AUXILIARES (Simulando Carga Inicial)
    # -------------------------------------------------------------
    # Em produção, os dados de aeroportos viriam de outra tabela da ANAC. 
    # Aqui, vamos extrair os códigos únicos que aparecem nos voos para garantir a integridade.
    
    aeroportos_unicos = pd.concat([df['id_aeroporto_origem'], df['id_aeroporto_destino']]).dropna().unique()
    df_aeroportos = pd.DataFrame({
        'id_aeroporto': aeroportos_unicos,
        'nome_aeroporto': [f"Aeroporto {icao}" for icao in aeroportos_unicos], # Placeholder técnico
        'cidade': ['Desconhecida'] * len(aeroportos_unicos),
        'estado': ['XX'] * len(aeroportos_unicos),
        'regiao': ['Desconhecida'] * len(aeroportos_unicos)
    })
    
    companhias_unicas = df['id_companhia'].dropna().unique()
    df_companhias = pd.DataFrame({
        'id_companhia': companhias_unicas,
        'nome_empresa': [f"Companhia {icao}" for icao in companhias_unicas], # Placeholder técnico
        'nacionalidade': ['Brasileira'] * len(companhias_unicas)
    })
    
    # Salva Dimensões (Evitando duplicar chaves primárias)
    with engine.connect() as conn:
        for _, row in df_aeroportos.iterrows():
            conn.execute(text("""
                INSERT INTO dim_aeroportos (id_aeroporto, nome_aeroporto, cidade, estado, regiao)
                VALUES (:id_aeroporto, :nome_aeroporto, :cidade, :estado, :regiao)
                ON CONFLICT (id_aeroporto) DO NOTHING;
            """), dict(row))
            
        for _, row in df_companhias.iterrows():
            conn.execute(text("""
                INSERT INTO dim_companhias (id_companhia, nome_empresa, nacionalidade)
                VALUES (:id_companhia, :nome_empresa, :nacionalidade)
                ON CONFLICT (id_companhia) DO NOTHING;
            """), dict(row))
        conn.commit()

    # Popular dim_tempo com base nas datas de partida real
    populate_dim_tempo(engine, df['data_partida_real'])
    
    # -------------------------------------------------------------
    # 2. POPULAR TABELA FATO (`fato_voos`)
    # -------------------------------------------------------------
    print("Preparando dados para a tabela Fato...")
    df_fato = pd.DataFrame()
    df_fato['numero_voo'] = df['numero_voo'].astype(str)
    df_fato['codigo_autorizacao'] = df['codigo_autorizacao'].astype(str)
    df_fato['id_companhia'] = df['id_companhia'].astype(str)
    df_fato['id_aeroporto_origem'] = df['id_aeroporto_origem'].astype(str)
    df_fato['id_aeroporto_destino'] = df['id_aeroporto_destino'].astype(str)
    
    # Coalesce de datas: Se a partida real for nula (voo cancelado), usamos a partida prevista
    df_fato['data_partida'] = pd.to_datetime(df['data_partida_real']).dt.date
    df_fato['data_partida'] = df_fato['data_partida'].fillna(pd.to_datetime(df['data_partida_prevista']).dt.date)
    
    df_fato['atraso_partida_minutos'] = df['atraso_partida_minutos'].fillna(0).astype(int)
    df_fato['atraso_chegada_minutos'] = df['atraso_chegada_minutos'].fillna(0).astype(int)
    df_fato['status_voo'] = df['status_voo'].astype(str)
    
    # Mantém apenas registros com chaves essenciais preenchidas
    df_fato.dropna(subset=['id_companhia', 'id_aeroporto_origem', 'id_aeroporto_destino', 'data_partida'], inplace=True)
    
    print(f"Total de registros prontos para inserção: {len(df_fato)}")
    
    # Insere os dados na tabela Fato
    if not df_fato.empty:
        df_fato.to_sql("fato_voos", engine, if_exists="append", index=False)
        print(f"✈️ Tabela fato_voos atualizada com sucesso! {len(df_fato)} registros inseridos.")
    else:
        print("⚠️ DataFrame da Fato ficou vazio após o tratamento.")

if __name__ == "__main__":
    load_silver_to_gold(year=2026, month=1)