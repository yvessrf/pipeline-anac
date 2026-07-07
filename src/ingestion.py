import os
import requests
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BRONZE_DIR = os.path.join(BASE_DIR, "data", "bronze")

def download_vra_data(year: int, month:int) -> str:
    """
    Baixa dos dados de VRA (Voos Regulares Ativos) da ANAC por ano/mês e salva em formato bruto (diretório Bronze)
    
    """
    
    meses = ["", "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", 
             "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"]
    
    mes_pasta = f"{month:02d}%20-%20{meses[month]}"
    
    
    url = f"https://sistemas.anac.gov.br/dadosabertos/Voos%20e%20opera%C3%A7%C3%B5es%20a%C3%A9reas/Voo%20Regular%20Ativo%20%28VRA%29/{year}/{mes_pasta}/VRA_{year}{month}.csv"
    
    output_path = os.path.join(BRONZE_DIR, f"vra_{year}_{month:02d}.csv")
    os.makedirs(BRONZE_DIR, exist_ok=True)
    
   
    
    try:
        # Usamos stream=True para baixar em pedaços (chunks) e poupar memória RAM
        with requests.get(url, stream=True, timeout=30) as response:
            # Verifica se a URL existe e o arquivo está disponível
            response.raise_for_status()
            
            with open(output_path, "wb") as f:
                # Baixa e escreve o arquivo em blocos de 8KB
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        
        print(f"Download concluído com sucesso! Salvo em: {output_path}")
        return output_path

    except requests.exceptions.HTTPError as http_err:
        print(f"Erro HTTP (Arquivo não encontrado ou servidor fora do ar): {http_err}")
    except requests.exceptions.ConnectionError as conn_err:
        print(f"Erro de Conexão (Verifique sua internet): {conn_err}")
    except Exception as e:
        print(f"Erro inesperado: {e}")
    
    return ""

if __name__ == "__main__":
    # Ponto de entrada para testes locais
    # Vamos tentar baixar o dado de Janeiro de 2024 como teste
    test_year = 2026
    test_month = 1
    
    print(f"Iniciando pipeline de Ingestão (Camada Bronze)...")
    download_vra_data(year=test_year, month=test_month)
    
    