import argparse
import csv
from submission import Submission
import random
import re

def yellow(text: str) -> str:
    return f"\033[93m{text}\033[0m"

def red(text: str) -> str:
    return f"\033[91m{text}\033[0m"

def corrigir_titulo(texto: str) -> str:
    texto = texto.lower()  # começa tudo em minúsculas
    # função auxiliar: capitaliza a letra após a pontuação
    def capitaliza(match):
        return match.group(1) + match.group(2).upper()
    # capitaliza início do texto
    texto = re.sub(r'^([a-z])', lambda m: m.group(1).upper(), texto)
    # capitaliza após ., !, ?, : 
    texto = re.sub(r'([\.!?:]\s*)([a-z])', capitaliza, texto)
    return texto

class Item:
    def __init__(self):
        self.label: str = ""
        self.exatas = 0
        self.tecnologia = 0
        self.design = 0
        self.humanas = 0

    def get_dict(self) -> dict[str, int]:
        return {
            "exatas": self.exatas,
            "tecnologia": self.tecnologia,
            "design": self.design,
            "humanas": self.humanas,
        }

    def __str__(self):
        return f"label={self.label}, exatas={self.exatas:>2}, tecno={self.tecnologia:>2}, design={self.design:>2}, humanas={self.humanas:>2}"

def load_items(input_csv: str) -> dict[str, Item]:
    items: dict[str, Item] = {}
    with open(input_csv, newline='', encoding='utf-8') as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            item = Item()
            item.label = row.get("label", "")
            item.exatas = int(row.get("exatas", 0))
            item.tecnologia = int(row.get("tecnologia", 0))
            item.design = int(row.get("design", 0))
            item.humanas = int(row.get("humanas", 0))
            items[item.label] = item
    return items

def absolute_count(items: dict[str, Item]) -> dict[str, int]:
    total_scores: dict[str, int] = {"exatas": 0, "tecnologia": 0, "design":0, "humanas":0}
    for item in items.values():
        total_scores["exatas"] += item.exatas
        total_scores["tecnologia"] += item.tecnologia
        total_scores["design"] += item.design
        total_scores["humanas"] += item.humanas

    print("Absolute")
    for key, value in total_scores.items():
        print("  ", key, value)
    return total_scores

def normalized_count(items: dict[str, Item]) -> dict[str, float]:
    normalized_scores: dict[str, float] = {"exatas": 0, "tecnologia": 0, "design":0, "humanas":0}
    for value in items.values():
        total = value.exatas + value.tecnologia + value.design + value.humanas
        if total == 0:
            continue
        normalized_scores["exatas"] += value.exatas / total
        normalized_scores["tecnologia"] += value.tecnologia / total
        normalized_scores["design"] += value.design / total
        normalized_scores["humanas"] += value.humanas / total

    print("Pondered")
    for key, value in normalized_scores.items():
        print("  ", key, f"{value:.2f}")
    return normalized_scores

def categorical_count(items: dict[str, Item]) -> dict[str, int]:
    number_count: dict[str, int] = {"exatas": 0, "tecnologia": 0, "design":0, "humanas":0, "tec_exatas":0, "tec_humanas":0, "tec_design":0}
    for value in items.values():
        # select the category with the highest count
        category = sorted(
            [
                ("exatas", value.exatas),
                ("tecnologia", value.tecnologia),
                ("design", value.design),
                ("humanas", value.humanas),
            ],
            key=lambda x: x[1],
            reverse=True,
        )
        if category[0][0] == "tecnologia":
            if category[1][0] == "exatas":
                number_count["tec_exatas"] += 1
            elif category[1][0] == "humanas":
                number_count["tec_humanas"] += 1
            elif category[1][0] == "design":
                number_count["tec_design"] += 1
            else:
                print(category)
                raise ValueError("Inconsistent state")
        else:
            number_count[category[0][0]] += 1

    print("Number")
    total_items_count = 0
    for key, value in number_count.items():
        if value == 0:
            continue
        print("  ", key, f"{value}")
        total_items_count += value
    print("Total", f"{total_items_count}")
    return number_count


class Entry:
    def __init__(self, label: str, value: int):
        self.label = label
        self.value = value

def rand_select(categories: list[str], avaliable: dict[str, Item]) -> str:
    selection_list: list[Entry] = []
    for item in avaliable.values():
        entry = Entry(item.label, 0)
        for cat in categories:
            v = item.get_dict().get(cat, 0)
            entry.value += v * v
        selection_list.append(entry)

    sorted_list = sorted(selection_list, key=lambda x: x.value, reverse=True)
    pesos = [1/(i+1) for i in range(len(sorted_list))]
    escolhido = random.choices(sorted_list, weights=pesos, k=1)[0]
    return escolhido.label

    # r = random.uniform(0, total)
    # cumulative = 0
    # for entry in selection_list:
    #     cumulative += entry.value
    #     if r <= cumulative:
    #         return entry.label
    
    # return selection_list[-1].label

def rand_select_and_remove(categories: list[str], cat_dict: dict[str, Item], avaliable_submissions: dict[str, Submission]) -> Submission | None:
    if not avaliable_submissions:
        return None
    available: dict[str, Item] = {}
    for label, item in avaliable_submissions.items():
        available[label] = cat_dict.get(label, Item())

    label = rand_select(categories, available)
    item = avaliable_submissions[label]
    del avaliable_submissions[label]
    return item

def pad(s: str, width: int) -> str:
    if len(s) >= width:
        return s[:width]
    return s + " " * (width - len(s))

def select_and_print(letra: str, sala: int, categories: list[str], cat_dict: dict[str, Item], filtered: dict[str, Submission]):
    cat_text = red(", ".join(categories))
    print(f"Sessao {letra}{sala} categorias: {cat_text}")
    for _ in range(4):
        item = rand_select_and_remove(categories, cat_dict, filtered)
        if item is None:
            continue
        print(f"  {pad(corrigir_titulo(item.title), 100)} - {yellow(str(cat_dict[item.label]))}")

def main():
    parser = argparse.ArgumentParser(description="Ferramenta para processar submissões.")
    parser.add_argument("cat_csv", type=str, help="Caminho para o arquivo CSV com as categorias.")
    parser.add_argument("submission_csv", type=str, help="Caminho para o arquivo CSV de entrada.")

    args = parser.parse_args()
    cat_dict = load_items(args.cat_csv)
    submissions = Submission.load_from_csv(args.submission_csv)
    filtered: dict[str, Submission] = {}
    for label, sub in submissions.items():
        if sub.homologated:
            filtered[label] = sub
    

    for sessao in range(8):
        letra = chr(ord('A') + sessao)
        for sala in range(1, 8):
            if sala == 1:
                categories = ["exatas"]
                select_and_print(letra, sala, categories, cat_dict, filtered)
            elif sala == 2:
                categories = ["design"]
                select_and_print(letra, sala, categories, cat_dict, filtered)
            elif sala == 3:
                categories = ["humanas"]
                select_and_print(letra, sala, categories, cat_dict, filtered)
            elif sala == 4:
                categories = ["tecnologia", "exatas"]
                select_and_print(letra, sala, categories, cat_dict, filtered)
            elif sala == 5:
                categories = ["tecnologia", "exatas"]
                select_and_print(letra, sala, categories, cat_dict, filtered)
            elif sala == 6:
                categories = ["tecnologia", "design"]
                select_and_print(letra, sala, categories, cat_dict, filtered)
            elif sala == 7:
                categories = ["tecnologia", "humanas"]
                select_and_print(letra, sala, categories, cat_dict, filtered)
if __name__ == "__main__":
    main()
