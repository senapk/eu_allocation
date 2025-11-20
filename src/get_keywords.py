from openai import OpenAI
import argparse
import json
from llm_data import LLMData
from llm import LLM
from llm_gpt import GPT
from llm_ollama import OLLAMA

# Exemplo:
if __name__ == "__main__":
    
    parser = argparse.ArgumentParser(description="Extrai keywords de um texto usando LLM.")
    parser.add_argument("--files", type=str, nargs="+", required=True, help="Caminho para o arquivo de texto.")
    parser.add_argument("--qtd", type=int, default=10, help="Quantidade de keywords a extrair.")
    parser.add_argument("--version", type=int, default=1, help="Versão das keywords.")
    parser.add_argument("--print", action='store_true', help="Imprime as keywords extraídas ao invés de salvar.")
    args = parser.parse_args()

    llm: LLM = OLLAMA()

    for i, file in enumerate(args.files):
        with open(file, "r", encoding="utf-8") as f:
            content = f.read()
        json_file = file.replace(".txt", ".json")
        llm_data = LLMData().load_from_file(json_file, force=True)
        if llm_data.keywords_version == args.version:
            print(f"{i}/{len(args.files)} Arquivo {json_file} já está na versão {args.version}, pulando.")
            continue
        keywords = llm.get_keywords(content, args.qtd)
        llm_data.keywords = keywords
        llm_data.keywords_version = args.version
        if args.print:
            print(f"Keywords para {json_file}:")
            print(json.dumps(keywords, ensure_ascii=False, indent=2))
            continue
        llm_data.save_to_file(json_file)
        print(f"{i}/{len(args.files)} Salvo {json_file} com {len(keywords)} keywords.")
