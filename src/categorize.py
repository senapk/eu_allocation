import os
import json
from llm_data import LLMData
import argparse
import time

# from cat_gemini import fazer_match
from llm import LLM
from llm_gpt import GPT
from llm_ollama import OLLAMA

"""
Função para pontuar (de 0 a 10) o quanto uma lista de palavras-chave 
se enquadra em cada categoria fornecida.

Args:
    keywords: Uma lista de palavras-chave a serem analisadas.
    categories: Um dicionário onde a chave é o nome da categoria e o valor é 
                a descrição textual dos temas da categoria.

Returns:
    Um dicionário com o nome da categoria como chave e a pontuação (0-10) como valor.
"""

def exemplo():
    # 1. Definição das Categorias (o seu exemplo)
    CATEGORIES = {
        "theory_algorithms": "algoritmos, otimização, matemática, lógica, complexidade, física computacional",
        "hardware_embedded_robotics": "circuitos, robótica, prototipação, sistemas embarcados, iot",
        "systems_architecture": "sistemas operacionais, compiladores, arquitetura de computadores, concorrência, baixo nível",
        "networking_distributed": "redes, protocolos, redes sem fio, sistemas distribuídos, iot em escala",
        "platform_infrastructure": "segurança, infraestrutura, nuvem, devops, observabilidade",
        "software_engineering": "linguagens de programação, engenharia de software, testes, qualidade, paradigmas",
        "data_ai": "estatística, machine learning, deep learning, data mining, visão computacional, nlp, engenharia de dados",
        "databases_storage": "modelagem de dados, bancos de dados, sql/no-sql, otimização, big data, armazenamento",
        "applications_services": "aplicativos, produtos digitais, sistemas, empreendedorismo, negócios",
        "design_hci": "design, ux/ui, arte digital, ihc, experiência do usuário",
        "graphics_multimedia": "computação gráfica, animação, renderização, simulação, ar/vr",
        "human_social": "pedagogia, gestão, psicologia, ética, impacto social da tecnologia"
    }
    # 2. Definição das Palavras-Chave de Teste
    KEYWORDS_TEST = ["programação em python", "ensino de programação", "uso de llm", "aprendizado"]

    # 3. Execução da Função
    print("--- Palavras-Chave de Entrada ---")
    print(KEYWORDS_TEST)
    print("\n--- Resultado do Match de Afinidade (0-10) ---")

    llm: LLM = GPT()
    # Chama a função
    affinity_scores = llm.score_match(KEYWORDS_TEST, CATEGORIES)

    # Imprime o resultado formatado
    if affinity_scores:
        # Ordena o dicionário por pontuação decrescente para melhor visualização
        sorted_scores = dict(sorted(affinity_scores.items(), key=lambda item: item[1], reverse=True))
        
        # Imprime os resultados formatados
        for category, score in sorted_scores.items():
            print(f"| {category.ljust(30)} | {'⭐' * (score // 2)} ({score}/10)")

def main():
    parser = argparse.ArgumentParser(description="Classificador de afinidade usando Gemini API")
    parser.add_argument("--info", "-i", type=str, required=True, help="Json de referencia com os revisores ou das categorias")
    parser.add_argument("--files", "-f", nargs='+', type=str, help="lista de arquivos a serem categorizados")
    parser.add_argument("--print", "-p", action='store_true', help="Imprimir resultados")
    exclusive = parser.add_mutually_exclusive_group(required=True)
    exclusive.add_argument("--cat", "-c", action='store_true', help="Processar input como categorias")
    exclusive.add_argument("--rev", "-r", action='store_true', help="Processar input como revisores")
    args = parser.parse_args()

    llm: LLM = OLLAMA()

    scores_attr = None
    process_name = None

    if args.cat:
        scores_attr = "categories_scores"
        process_name = "categories"
    else: # args.rev:
        scores_attr = "revisors_scores"
        process_name = "reviewers"

    for i, file in enumerate(args.files):
        if not os.path.isfile(file):
            print("File not found")
            continue
        if not file.endswith(".json"):
            print("Skipping non-JSON file:", file)
            continue
        
        llm_data = LLMData().load_from_file(file)

        
        # Lógica de carregamento de dados e pontuação
        try:
            with open(args.info, "r", encoding="utf-8") as f:
                data_to_score = json.load(f)
        except Exception as e:
            print(f"Error loading info file {args.info}: {e}")
            continue

        # remove data that is already cached
        remaining_data_to_score = {}
        cached_scores = {}
        for key in data_to_score:
            if data_to_score[key] not in llm_data.cache:
                remaining_data_to_score[key] = data_to_score[key]
            else:
                cached_scores[key] = llm_data.cache[data_to_score[key]]

        inicio = time.perf_counter()
        scores = {}
        if remaining_data_to_score:
            scores = llm.score_match(llm_data.keywords, remaining_data_to_score)
            print(f"Tempo de resposta score_match: {time.perf_counter() - inicio:.2f} segundos")        
            if scores is None:
                print("Error processing file:", file)
                continue
        
        # Combine cached scores with newly computed scores
        scores.update(cached_scores)
        if args.print:
            sorted_scores = dict(sorted(scores.items(), key=lambda item: item[1], reverse=True))    
            print(json.dumps(sorted_scores, indent=4))
        elif remaining_data_to_score:
            print("Saving new info to file")
            llm_data.cache.update({data_to_score[key]: scores[key] for key in scores})
            setattr(llm_data, scores_attr, scores)
            llm_data.save_to_file(file)
        print(f"Processed {process_name} for file {i+1}/{len(args.files)}: {file}")

if __name__ == "__main__":
    main()