import argparse
import json
import os
from llm_data import LLMData

def main():
    parser = argparse.ArgumentParser(description="Classificador de afinidade usando Gemini API")
    parser.add_argument("--info", "-i", type=str, required=True, help="Json de referencia com os revisores ou das categorias")
    parser.add_argument("--files", "-f", nargs='+', type=str, help="lista de arquivos a serem categorizados")
    parser.add_argument("--print", "-p", action='store_true', help="Imprimir resultados")
    exclusive = parser.add_mutually_exclusive_group(required=True)
    exclusive.add_argument("--cat", "-c", action='store_true', help="Processar input como categorias")
    exclusive.add_argument("--rev", "-r", action='store_true', help="Processar input como revisores")
    args = parser.parse_args()

    info_reference = json.load(open(args.info, "r", encoding="utf-8"))
    for file in args.files:
        if not os.path.isfile(file):
            print("File not found")
            continue
        if not file.endswith(".json"):
            print("Skipping non-JSON file:", file)
            continue
        
        llm_data = LLMData().load_from_file(file)
        for item_key in info_reference:
            if info_reference[item_key] in llm_data.cache:
                print(f"Item key {item_key} already in cache, skipping.")
                continue
            print(f"Processing item key: {item_key}")
            if args.cat:
                if not item_key in llm_data.categories_scores:
                    print(f"Category key {item_key} not found in llm_data.categories_scores")
                else:
                    print(f"Adding to cache category key {item_key}")
                    llm_data.cache[info_reference[item_key]] = llm_data.categories_scores[item_key]
            elif args.rev:
                if not item_key in llm_data.revisors_scores:
                    print(f"Revisor key {item_key} not found in llm_data.revisors_scores")
                else:
                    print(f"Adding to cache revisor key {item_key}")
                    llm_data.cache[info_reference[item_key]] = llm_data.revisors_scores[item_key]
        if args.print:
            print(json.dumps(llm_data.cache, indent=4))
        else:
            print("Saving new info to file")
            llm_data.save_to_file(file)
main()