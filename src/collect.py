import argparse
import os
import csv
import json

class FileData:
    def __init__(self, label: str, keywords: list[str], categories: dict[str, int], revisors: dict[str, float]):
        self.label = label
        self.keywords = keywords
        self.categories = categories
        self.revisors = revisors

def load_file_data(file_path: str) -> FileData:
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    label = data.get("label", "")
    keywords = data.get("keywords", [])
    categories = data.get("categories", {})
    revisors = data.get("revisors", {})

    return FileData(label, keywords, categories, revisors)

def save_keywords_csv(file_data_list: list[FileData], output_path: str):
    with open(output_path, "w", newline="", encoding="utf-8") as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(["label", "keywords"])
        for file_data in file_data_list:
            writer.writerow([file_data.label] + file_data.keywords)
    
def save_categories_csv(file_data_list: list[FileData], output_path: str):
    with open(output_path, "w", newline="", encoding="utf-8") as csvfile:
        writer = csv.writer(csvfile)
        header = ["label"] + list({cat for fd in file_data_list for cat in fd.categories.keys()})
        writer.writerow(header)
        for file_data in file_data_list:
            row = [file_data.label] + [file_data.categories.get(cat, 0) for cat in header[1:]]
            writer.writerow(row)
    
def save_revisors_scores_csv(file_data_list: list[FileData], output_path: str):
    with open(output_path, "w", newline="", encoding="utf-8") as csvfile:
        writer = csv.writer(csvfile)
        header = ["label"] + list({rev for fd in file_data_list for rev in fd.revisors.keys()})
        writer.writerow(header)
        for file_data in file_data_list:
            row = [file_data.label] + [file_data.revisors.get(rev, 0.0) for rev in header[1:]]
            writer.writerow(row)

def parse_args():
    parser = argparse.ArgumentParser(
        description="Coletar dados extraídos dos PDFs em um único CSV"
    )

    parser.add_argument(
        "--keywords", '-k',
        type=str,
        help="Caminho para o arquivo CSV de saída com as palavras-chave coletadas",
    )
    parser.add_argument(
        "--categories", '-c',
        type=str,
        help="Caminho para o arquivo CSV de saída com as categorias coletadas",
    )
    parser.add_argument(
        "--revisors", '-r',
        type=str,
        help="Caminho para o arquivo CSV de saída com os scores dos revisores",
    )
    parser.add_argument(
        "input_files",
        type=str,
        nargs="+",
        help="Lista de arquivos de entrada json para processar"
    )

    args = parser.parse_args()
    return args

def main():
    args = parse_args()
    input_files = args.input_files

    file_data_list: list[FileData] = []
    for input_file in input_files:
        file_data = load_file_data(input_file)
        file_data_list.append(file_data)

    if args.keywords:
        if not args.keywords.endswith(".csv"):
            raise ValueError("O arquivo de saída de palavras-chave deve ter extensão .csv")
        save_keywords_csv(file_data_list, args.keywords)
    if args.categories:
        if not args.categories.endswith(".csv"):
            raise ValueError("O arquivo de saída de categorias deve ter extensão .csv")
        save_categories_csv(file_data_list, args.categories)
    if args.revisors:
        if not args.revisors.endswith(".csv"):
            raise ValueError("O arquivo de saída de scores dos revisores deve ter extensão .csv")
        save_revisors_scores_csv(file_data_list, args.revisors)


    
if __name__ == "__main__":
    main()
