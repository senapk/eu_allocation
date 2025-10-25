import os
import pandas as pd
import json
import argparse
import time
from google import genai
from google.genai import types

MODEL_NAME = "gemini-2.5-flash" 

class Path:
    TEXT_SUFFIX = '.txt'
    INFO_SUFFIX = '.json'

class Info:
    def __init__(self, key: str, question: str):
        self.dict_key: str = key
        self.question: str = question

class Header:
    label = "label"
    keywords = "keywords"
    categories = "categories"
    revisors = "revisors"
    name = "name"

class Revisor:
    def __init__(self, name: str, type: str, email: str, field_list: list[str]):
        self.name = name
        self.type = type
        self.email = email
        self.field_list = field_list

class Prompt:
    keywords_count = 10
    keywords: Info = Info("keywords", f"Liste {keywords_count} palavras-chave que descrevem o conteúdo deste trabalho.")
    categories: Info = Info("categories", "Pontue de 0 a 10 para cada uma das seguintes categorias, onde 0 significa 'não tem a ver' e 10 significa 'tem tudo a ver'.")
    questions: list[Info] = [
        Info("exatas", "O quanto este trabalho está relacionado à área de Exatas, Matemática, Física, Algorítmos e Conhecimento predominantemente abstrato?"),
        Info("tecnologia", "O quanto este trabalho está relacionado à área de Tecnologia, Ferramentas, Programação?"),
        Info("design", "O quanto este trabalho está relacionado à área de Arte, Design, IHC?"),
        Info("humanas", "O quanto este trabalho está relacionado à área de Pedagogia, Filosofia, Empreendedorismo e Gestão?"),
    ]
    revisors: Info = Info("revisors", "Lista de revisores com suas pontuações de adequação para revisar o documento.")

    @staticmethod
    def get_prompt(content: str, revisores: list[Revisor]) -> str:
        return (
            "Analise o documento texto fornecido e preencha o JSON de saída estritamente com as informações solicitadas. "
            "Texto do documento:"
            "---"
            f"{content}"
            "---"
            "Lista de revisores e suas áreas de atuação:"
            f"{'\n'.join([f'- {rev.name} : {", ".join(rev.field_list)}' for rev in revisores])}"
            "---"
            "Retorne estritamente o JSON especificado."
        )
    


# csv file has headers: name,type,email,field_1,field_2,field_3,field_4
def parse_revisor_from_csv(file_path: str) -> list[Revisor]:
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

def get_response_schema(revisores: list[Revisor]) -> types.Schema:
    """
    Define o esquema de retorno JSON para a análise completa do documento,
    incluindo palavras-chave, pontuações de categoria e pontuações dos revisores.
    """
    
    # 1. Definição do Schema para 'scores' (Categorização do Texto)
    categories_schema = types.Schema(
        type=types.Type.OBJECT,
        description=Prompt.categories.question,
        properties={
            cat.dict_key: types.Schema(
                type=types.Type.INTEGER,
                description=cat.question,
                minimum=0,
                maximum=10
            ) for cat in Prompt.questions
        },
        required=[cat.dict_key for cat in Prompt.questions]
    )

    # 2. Definição do Schema para 'revisors_scores' (Pontuação dos Revisores)
    revisors_schema = types.Schema(
        type=types.Type.OBJECT,
        description="Pontuação de adequação do revisor (0 a 10) para o texto.",
        properties={
            revisor.name: types.Schema(
                type=types.Type.INTEGER,
                description=f"Pontuação de adequação do revisor {revisor.name} (0 a 10) considerando suas áreas de atuação {', '.join(revisor.field_list)}.",
                minimum=0,
                maximum=10
            ) for revisor in revisores
        }, required=[revisor.name for revisor in revisores]
    )

    # 3. Definição do Schema Final
    return types.Schema(
        type=types.Type.OBJECT,
        properties={
            Prompt.keywords.dict_key: types.Schema(
                type=types.Type.ARRAY,
                description=Prompt.keywords.question,
                items=types.Schema(type=types.Type.STRING)
            ),
            Prompt.categories.dict_key: categories_schema,
            Prompt.revisors.dict_key: revisors_schema # Chave para o item 3
        },
        required=[Prompt.keywords.dict_key, Prompt.categories.dict_key, Prompt.revisors.dict_key]
    )

def gerar_conteudo_com_json(
    label: str, 
    client: genai.Client, 
    model_name: str, 
    revisores: list[Revisor],
    content: str
) -> dict | None:
    prompt = Prompt.get_prompt(content, revisores)
    response_schema = get_response_schema(revisores)
    max_retries = 5
    retry_delay = 5
    response = None

    # Lógica de Tentar Novamente (Retry)
    for attempt in range(max_retries):
        try:
            print(f"   Tentativa {attempt + 1}/{max_retries}...")
            response = client.models.generate_content(
                model=model_name,
                contents=[prompt],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=response_schema
                )
            )
            # Se a chamada foi bem-sucedida, saia do loop de retry
            break 
        except Exception as e:
            error_str = str(e)
            
            if "503 UNAVAILABLE" in error_str:
                if attempt < max_retries - 1:
                    print(f"   ⚠️ Modelo sobrecarregado (503). Esperando {retry_delay}s para tentar novamente.")
                    time.sleep(retry_delay)
                    retry_delay *= 2 # Exponential Backoff
                    continue
                else:
                    print(f"   ❌ Falha após {max_retries} tentativas. Pulando o arquivo.")
                    return None
            elif "429" in error_str:
                raise Exception("429 Too Many Requests - Rate limit exceeded.")
            else:
                print(f"   ❌ ERRO fatal na API para {label}: {e}")
                return None
    
    # Processamento do Resultado (Se a requisição foi bem-sucedida)
    if response is not None:
        try:
            json_data = json.loads(response.text)
            result_dict = {
                Header.label: label,
                Header.keywords: json_data.get(Prompt.keywords.dict_key, []),
                Header.categories: json_data.get(Prompt.categories.dict_key, {}),
                Header.revisors: json_data.get(Prompt.revisors.dict_key, {}),
            }
            return result_dict
            
        except (json.JSONDecodeError, AttributeError) as e:
            print(f"   ERRO ao decodificar JSON para {label}. Resposta: {response.text[:100]}...")


def init_client() -> genai.Client:
    try:
    # O cliente lerá a chave da variável de ambiente GOOGLE_API_KEY
        return genai.Client()
    except Exception as e:
        print("ERRO: Falha ao inicializar o cliente Gemini.")
        print("Verifique se a variável de ambiente GOOGLE_API_KEY está definida.")
        exit()

def process_file(
    label: str,
    gemini_client: genai.Client,
    revisores: list[Revisor],
    text_file: str,
    json_file: str
):
    print(f"Processando {text_file}...")
    content = open(text_file).read()
    data = gerar_conteudo_com_json(label=label, client=gemini_client, model_name=MODEL_NAME, revisores=revisores, content=content)
    with open(json_file, 'w') as f:
        json.dump(data, f, ensure_ascii=False, indent=4)
    print(f"   ✅ Processado e salvo em {json_file}.")

def main():
    parser = argparse.ArgumentParser(description="Transforma PDFs em arquivos de texto.")
    parser.add_argument('revisores_csv', help='Caminho para o arquivo CSV contendo os revisores.')
    parser.add_argument('pdf_files', nargs='+', help='Caminhos para os arquivos PDF a serem processados.')
    parser.add_argument('--force', action='store_true', help='Força a reprocessar arquivos mesmo que o arquivo de texto já exista.')
    args = parser.parse_args()

    gemini_client = init_client()

    if args.revisores_csv.endswith('.csv') is False:
        print("ERRO: O arquivo de revisores deve ser um arquivo CSV.")
        exit()
    revisores = parse_revisor_from_csv(args.revisores_csv)

    count = 1
    for pdf_file in args.pdf_files:
        print(f"\n[{count}/{len(args.pdf_files)}] Arquivo: {pdf_file}")
        count += 1
        label = os.path.basename(pdf_file).replace(".pdf", "")
        text_file = pdf_file.replace('.pdf', Path.TEXT_SUFFIX)
        json_file = pdf_file.replace(".pdf", Path.INFO_SUFFIX)

        if not args.force and os.path.exists(json_file):
            continue
        try:
            process_file(label, gemini_client, revisores, text_file, json_file)
        except Exception as e:
            print(f"Falha ao processar: {pdf_file}, erro: {e}")
            if "429" in str(e):
                print("Limite de requisições excedido. Por favor, aguarde antes de tentar novamente.")
                break

if __name__ == "__main__":



    main()