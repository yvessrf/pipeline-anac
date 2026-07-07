# ANAC Data Pipeline: Arquitetura Medalhão Resiliente com Python & PostgreSQL


Este é um projeto de engenharia de dados focado na construção de um pipeline ETL (Extract, Transform, Load) ponta a ponta, para processar os dados históricos de voos do **VRA (Voo Regular Ativo) da ANAC**. 

---

## Arquitetura do Projeto (Medalhão)

O pipeline foi estruturado seguindo as melhores práticas de governança e organização em camadas de dados:

1. **Camada Bronze (Raw):** Ingestão automatizada via API da ANAC com passagem dinâmica de parâmetros (Mês/Ano). O download realiza um parse de strings para mapear pastas estendidas (Ex: `01 - Janeiro`) e salva os dados brutos em formato `.csv`.
2. **Camada Silver (Trusted):** Processamento, limpeza pesada e enriquecimento dos dados com Pandas. Conversão e salvamento eficiente em arquivos `.parquet` com compressão Snappy.
3. **Camada Gold (Analytical):** Modelagem dimensional (Star Schema) injetada diretamente em um banco de dados relacional PostgreSQL armazenado em um container Docker.

