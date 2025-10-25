import os
import pandas as pd
import json
import argparse
import time
import requests

# --- Configurações do Ollama ---
OLLAMA_BASE_URL = "http://localhost:11434"
# Modelo recomendado para performance e capacidade de instrução
MODEL_NAME = "llama3.2:3b" 
# Timeout generoso para o 3b em CPU/hardware mais lento
DEFAULT_TIMEOUT = 600 
# --- Fim das Configurações ---


class Path:
    TEXT_SUFFIX = '.txt'
    INFO_SUFFIX = '.json'

class Header:
    label = "label"
    keywords = "keywords"
    revisors_scores = "revisors_scores" # Nome da chave no JSON final

class Revisor:
    def __init__(self, name: str, type: str, email: str, field_list: list[str]):
        self.name = name
        self.type = type
        self.email = email
        self.field_list = field_list

# --- Lógica de Prompts ---

class PromptKeywords:
    keywords_count = 10
    keywords_key = "keywords"
    keywords_question = f"Liste EXATAMENTE {keywords_count} palavras-chave ou textos curtos que descrevem o conteúdo deste trabalho. Cada item deve ser uma string única."

    @staticmethod
    def get_prompt(content: str) -> str:
        json_desc = (
            f'{{\n'
            f'    "{PromptKeywords.keywords_key}": [array de EXATAMENTE {PromptKeywords.keywords_count} strings que são palavras-chave]\n'
            f'}}'
        )
        return (
            f"Analise o documento texto fornecido. Sua ÚNICA tarefa é extrair e retornar uma lista com EXATAMENTE {PromptKeywords.keywords_count} palavras-chave. "
            "Preencha o JSON de saída estritamente com a informação solicitada. "
            "A saída DEVE ser estritamente um objeto JSON válido, aderindo à seguinte estrutura:\n\n"
            f"Estrutura JSON Esperada:\n{json_desc}\n\n"
            "Texto do documento:"
            "---"
            f"{content}"
            "---"
            "Retorne estritamente o JSON especificado e NADA MAIS."
        )

class PromptReviewers:
    # Removido: revisors_key = Header.revisors_scores

    @staticmethod
    def get_json_structure_description(revisores: list[Revisor]) -> str:
        """Gera a string do esquema JSON esperada, agora sem a chave principal 'revisors_scores'."""
        
        # O modelo deve retornar o dicionário de pontuações DIRETAMENTE.
        revisors_props = ',\n    '.join([
            f'"{revisor.name}": [integer de 0 a 10 - Pontuação de adequação considerando as áreas de atuação {", ".join(revisor.field_list)}]' for revisor in revisores
        ])
        
        # A saída esperada do Ollama é o objeto raiz, não aninhado.
        return f'{{\n    {revisors_props}\n}}'

    @staticmethod
    def get_prompt(keywords: list[str], revisores: list[Revisor]) -> str:
        """Gera o prompt para pontuar revisores com base nas keywords."""
        json_desc = PromptReviewers.get_json_structure_description(revisores)

        keywords_str = ', '.join(keywords)
        revisors_str = '\n'.join([f'- {rev.name} (Áreas: {", ".join(rev.field_list)})' for rev in revisores])

        return (
            # Instrução MUITO mais clara e imperativa
            "Sua ÚNICA tarefa é gerar um objeto JSON onde as chaves são os NOMES COMPLETOS dos revisores listados "
            "e os valores são as pontuações de 0 a 10. Analise as palavras-chave e as áreas de atuação de cada revisor para determinar a pontuação. "
            "A saída DEVE ser estritamente um objeto JSON válido, aderindo à seguinte estrutura:\n\n"
            f"Estrutura JSON Esperada (Chave: Nome do Revisor, Valor: Pontuação de 0 a 10):\n{json_desc}\n\n"
            f"Palavras-chave do Documento:\n"
            f"---{keywords_str}---"
            f"\n\nLista de Revisores e Áreas de Atuação:\n"
            f"---{revisors_str}---"
            "\n\nRetorne estritamente o JSON ESPECIFICADO E NADA MAIS. Não inclua chaves aninhadas ou listas de nomes/áreas."
        )


# --- Funções de Apoio ---

def check_ollama_server(url: str):
    """Verifica se o servidor Ollama está acessível e pronto."""
    print(f"Verificando conexão com Ollama em {url}...")
    try:
        response = requests.get(f"{url}/api/tags", timeout=10)
        response.raise_for_status()
        print("✅ Ollama conectado com sucesso.")
    except requests.exceptions.ConnectionError:
        print(f"❌ ERRO: Não foi possível conectar ao Ollama em {url}.")
        print("Certifique-se de que o Ollama está em execução.")
        exit(1)
    except requests.exceptions.RequestException as e:
        print(f"❌ ERRO: Falha ao se comunicar com o Ollama: {e}")
        exit(1)

def parse_revisor_from_csv(file_path: str) -> list[Revisor]:
    """Lê e parseia a lista de revisores de um arquivo CSV."""
    if not os.path.exists(file_path):
        print(f"ERRO: O arquivo de revisores CSV '{file_path}' não foi encontrado.")
        exit()
    df = pd.read_csv(file_path)
    revisores: list[Revisor] = []
    for _, row in df.iterrows():
        field_list = [field for field in row[3:] if pd.notna(field)]
        revisor = Revisor(
            name=row['name'],
            type=row['type'],
            email=row['email'],
            field_list=field_list
        )
        revisores.append(revisor)
    return revisores

def call_ollama_api(label: str, prompt: str, model_name: str, timeout: int, max_retries: int = 3) -> dict | None:
    """Função genérica para chamar a API do Ollama e retornar um dicionário JSON."""
    url = f"{OLLAMA_BASE_URL}/api/generate"
    retry_delay = 5
    response_text = None
    
    payload = {
        "model": model_name,
        "prompt": prompt,
        "stream": False,
        "format": "json" 
    }

    for attempt in range(max_retries):
        try:
            print(f"   Tentativa {attempt + 1}/{max_retries}...")
            start_time = time.time()
            response = requests.post(url, json=payload, timeout=timeout)
            end_time = time.time()
            response.raise_for_status() 
            
            data = response.json()
            response_text = data.get('response', '').strip()
            
            print(f"   ⏱️ Sucesso em {end_time - start_time:.2f}s.")
            break 
            
        except requests.exceptions.HTTPError as e:
            # ... (Lógica de tratamento de erro HTTP)
            error_code = response.status_code
            if error_code in [500, 503]:
                if attempt < max_retries - 1:
                    print(f"   ⚠️ Erro de servidor Ollama ({error_code}). Esperando {retry_delay}s.")
                    time.sleep(retry_delay)
                    retry_delay *= 2
                    continue
                else:
                    print(f"   ❌ Falha após {max_retries} tentativas. Pulando.")
                    return None
            elif error_code == 404:
                 error_msg = response.json().get('error', str(e))
                 if "model" in error_msg.lower():
                    print(f"   ❌ ERRO: O modelo '{model_name}' não foi encontrado.")
                    return None
                 else:
                    print(f"   ❌ ERRO HTTP na API: {error_code} - {error_msg}")
                    return None
            else:
                print(f"   ❌ ERRO HTTP na API: {error_code} - {e}")
                return None
        
        except requests.exceptions.Timeout:
            print(f"   ❌ ERRO: A requisição excedeu o timeout de {timeout}s.")
            return None

        except requests.exceptions.RequestException as e:
            print(f"   ❌ ERRO de conexão: {e}")
            return None
        except Exception as e:
            print(f"   ❌ ERRO inesperado: {e}")
            return None

    if response_text:
        try:
            json_data = json.loads(response_text)
            return json_data
        except json.JSONDecodeError as e:
            print(f"   ❌ ERRO ao decodificar JSON. Resposta bruta: {response_text[:100]}...")
            return None
    return None

def process_file(
    label: str,
    revisores: list[Revisor],
    text_file: str,
    json_file: str
):
    """Executa a extração de keywords e a pontuação de revisores sequencialmente."""
    
    content = open(text_file, 'r', encoding='utf-8').read()
    final_data = {Header.label: label}
    keywords_list = None
    
    # ------------------------------------
    # 1. EXTRAÇÃO DE KEYWORDS (ETAPA 1/2)
    # ------------------------------------
    print(f"\n[1/2] Extraindo Keywords para {label}...")
    keywords_prompt = PromptKeywords.get_prompt(content)
    
    keywords_raw_data = call_ollama_api(label, keywords_prompt, MODEL_NAME, DEFAULT_TIMEOUT)
    
    if keywords_raw_data and keywords_raw_data.get(PromptKeywords.keywords_key):
        keywords_list = keywords_raw_data.get(PromptKeywords.keywords_key)
        final_data[Header.keywords] = keywords_list
        print(f"   ✅ Keywords obtidas: {len(keywords_list)} itens.")
    else:
        print("   ❌ Falha na extração de keywords. Não é possível prosseguir.")
        return

    # ------------------------------------
    # 2. PONTUAÇÃO DE REVISORES (ETAPA 2/2)
    # ------------------------------------
    print(f"[2/2] Pontuando Revisores para {label}...")
    revisors_prompt = PromptReviewers.get_prompt(keywords_list, revisores)
    
    # Nota: Não passamos o 'content' novamente, apenas keywords + revisores.
    revisors_raw_data = call_ollama_api(label, revisors_prompt, MODEL_NAME, DEFAULT_TIMEOUT)

    if revisors_raw_data:
        # Assumimos que a saída é o dicionário de pontuações diretamente, ex: {"Revisor A": 8, ...}
        final_data[Header.revisors_scores] = revisors_raw_data
        print("   ✅ Pontuação de revisores obtida.")
    else:
        print("   ❌ Falha na pontuação de revisores.")
        # Salvamos o JSON com o que conseguimos (keywords)
        pass 

    # ------------------------------------
    # 3. SALVAR RESULTADO FINAL
    # ------------------------------------
    with open(json_file, 'w', encoding='utf-8') as f:
        json.dump(final_data, f, ensure_ascii=False, indent=4)
    print(f"   ✅ Processo finalizado e salvo em {json_file}.")


def main():
    parser = argparse.ArgumentParser(description="Analisa documentos de texto usando Ollama em duas etapas: extração de Palavras-Chave e Pontuação de Revisores.")
    parser.add_argument('revisores_csv', help='Caminho para o arquivo CSV contendo os revisores.') 
    parser.add_argument('document_files', nargs='+', help='Caminhos para os arquivos de documento (.pdf ou .txt).')
    parser.add_argument('--force', action='store_true', help='Força a reprocessar arquivos mesmo que o arquivo de informações .json já exista.')
    args = parser.parse_args()

    # 1. Configurar e verificar Ollama
    check_ollama_server(OLLAMA_BASE_URL)

    # 2. Carregar Revisores (Necessário novamente)
    if not args.revisores_csv.endswith('.csv'):
        print("ERRO: O arquivo de revisores deve ser um arquivo CSV.")
        exit(1)
    revisores = parse_revisor_from_csv(args.revisores_csv)
    if not revisores:
        print("ERRO: Nenhuma informação de revisor foi carregada.")
        exit(1)
    print(f"✅ {len(revisores)} revisores carregados.")
    
    # 3. Processar Arquivos
    for doc_file in args.document_files:
        # ... (Lógica para determinar label, text_file e json_file)
        base_name = os.path.basename(doc_file)
        
        if base_name.lower().endswith(".pdf"):
            label = base_name.replace(".pdf", "")
            text_file = doc_file.replace('.pdf', Path.TEXT_SUFFIX)
            json_file = doc_file.replace(".pdf", Path.INFO_SUFFIX)
        elif base_name.lower().endswith(Path.TEXT_SUFFIX):
            label = base_name.replace(Path.TEXT_SUFFIX, "")
            text_file = doc_file
            json_file = doc_file.replace(Path.TEXT_SUFFIX, Path.INFO_SUFFIX)
        else:
            print(f"Aviso: Arquivo '{doc_file}' não é .pdf nem .txt. Pulando.")
            continue
        
        if not os.path.exists(text_file):
            print(f"❌ ERRO: Arquivo de texto '{text_file}' não encontrado.")
            continue
            
        if not args.force and os.path.exists(json_file):
            print(f"Arquivo de informação '{json_file}' já existe. Pulando (use --force para reprocessar).")
            continue
            
        try:
            print(f"\n--- Iniciando Processamento: {label} ---")
            process_file(label, revisores, text_file, json_file)
        except Exception as e:
            print(f"Falha ao processar: {doc_file}, erro: {e}")
            if "Rate limit exceeded" in str(e): 
                print("Exceção de limite de taxa capturada. Encerrando o processamento.")
                break

if __name__ == "__main__":
    main()