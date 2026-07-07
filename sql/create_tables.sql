-- Active: 1783429578276@@127.0.0.1@5433@anac_dw
-- ==========================================
-- 1. CRIAÇÃO DAS TABELAS DIMENSÃO
-- ==========================================

-- Dimensão Aeroportos
CREATE TABLE IF NOT EXISTS dim_aeroportos (
    id_aeroporto VARCHAR(4) PRIMARY KEY, -- Código ICAO (ex: SBGL, SBRJ)
    nome_aeroporto VARCHAR(150) NOT NULL,
    cidade VARCHAR(100),
    estado VARCHAR(2),
    regiao VARCHAR(20)
);

-- Dimensão Companhias Aéreas
CREATE TABLE IF NOT EXISTS dim_companhias (
    id_companhia VARCHAR(3) PRIMARY KEY, -- Código ICAO (ex: TAM, GLO, AZU)
    nome_empresa VARCHAR(150) NOT NULL,
    nacionalidade VARCHAR(50)
);

-- Dimensão Calendário / Tempo (Otimiza agrupamentos temporais)
CREATE TABLE IF NOT EXISTS dim_tempo (
    data DATE PRIMARY KEY,
    ano INT NOT NULL,
    mes INT NOT NULL,
    dia INT NOT NULL,
    dia_da_semana INT NOT NULL, -- 1 a 7
    trimestre INT NOT NULL
);

-- ==========================================
-- 2. CRIAÇÃO DA TABELA FATO
-- ==========================================

CREATE TABLE IF NOT EXISTS fato_voos (
    id_voo SERIAL PRIMARY KEY,
    numero_voo VARCHAR(10),
    codigo_autorizacao VARCHAR(10),
    id_companhia VARCHAR(3) REFERENCES dim_companhias(id_companhia),
    id_aeroporto_origem VARCHAR(4) REFERENCES dim_aeroportos(id_aeroporto),
    id_aeroporto_destino VARCHAR(4) REFERENCES dim_aeroportos(id_aeroporto),
    data_partida DATE REFERENCES dim_tempo(data),
    
    atraso_partida_minutos INT DEFAULT 0,
    atraso_chegada_minutos INT DEFAULT 0,
    status_voo VARCHAR(20),
    
    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ==========================================
-- 3. OTIMIZAÇÃO (ÍNDICES)
-- ==========================================
-- Criar índices nas chaves estrangeiras acelera drasticamente os JOINs analíticos
CREATE INDEX IF NOT EXISTS idx_fato_voos_origem ON fato_voos(id_aeroporto_origem);
CREATE INDEX IF NOT EXISTS idx_fato_voos_destino ON fato_voos(id_aeroporto_destino);
CREATE INDEX IF NOT EXISTS idx_fato_voos_data ON fato_voos(data_partida);