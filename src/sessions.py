import argparse
import csv
from submission import Submission
import random
import re
from llm_data import LLMData
from text import Color
import json




def fcat(item: dict[str, int]) -> str:
    sorted_cats = sorted(item.items(), key=lambda x: x[1], reverse=True)
    return ", ".join([f"{cat:<8}({score})" for cat, score in sorted_cats if score > 0])

def absolute_count(items: dict[str, dict[str, int]]) -> dict[str, int]:
    total_scores: dict[str, int] = {}
    for value in items.values():
        for cat, score in value.items():
            total_scores[cat] = total_scores.get(cat, 0) + score

    print("Absolute")
    for cat, value in total_scores.items():
        print(f"  {cat:<8} {value}")
    print("Percentage")
    sum_total = sum(total_scores.values())
    for cat, value in total_scores.items():
        print(f"  {cat:<8} {(value/sum_total)*100:.2f}%")
    return total_scores

def normalized_count(items: dict[str, dict[str, int]]) -> dict[str, float]:
    normalized_scores: dict[str, float] = {}
    for value in items.values():
        for cat in value.keys():
            normalized_scores[cat] = 0.0

    for value in items.values():
        total = sum(value.values())
        if total == 0:
            continue
        for cat, score in value.items():
            normalized_scores[cat] += score / total

    print("Pondered")
    for key, value in normalized_scores.items():
        print(f"  {key:<8} {value:.2f}")
    return normalized_scores

def categorical_count(items: dict[str, dict[str, int]]) -> dict[str, int]:
    number_count: dict[str, int] = {}
    for item in items.values():
        for cat in item.keys():
            number_count[cat] = 0
    for value in items.values():
        # select the category with the highest count
        category = sorted(
            [
                (cat, score) for cat, score in value.items()
            ],
            key=lambda x: x[1],
            reverse=True,
        )
        number_count[category[0][0]] += 1
        number_count[category[1][0]] += 1
        number_count[category[2][0]] += 1

    print("Number")
    total_items_count = 0
    for key, value in number_count.items():
        total_items_count += value
    for key, value in number_count.items():
        print(f"  {key:<8} {value/3:>5.2f} ({(value/(total_items_count))*100:.2f}%)")
    print("Total", f"{total_items_count}")
    return number_count


class Entry:
    def __init__(self, label: str, value: int):
        self.label = label
        self.value = value

def rand_select(categories: list[str], avaliable: dict[str, dict[str, int]]) -> str:
    selection_list: list[Entry] = []
    for label, item in avaliable.items():
        entry = Entry(label, 0)
        for cat in categories:
            v = item.get(cat, 0)
            entry.value += v * v
        selection_list.append(entry)

    sorted_list = sorted(selection_list, key=lambda x: x.value, reverse=True)
    pesos = [1/(i+1) for i in range(len(sorted_list))]
    escolhido = random.choices(sorted_list, weights=pesos, k=1)[0]
    return escolhido.label

class SessionAllocation:
    def __init__(self, papers_per_session: int, rooms: int, slots: int):
        self.rooms = rooms
        self.slots = slots
        self.results: dict[str, list[Submission]] = {}
        self.session_cat: dict[str, list[str]] = {}
        self.papers_per_session = papers_per_session
        self.available_submissions: dict[str, Submission] = {}
        self.cat_dict: dict[str, dict[str, int]] = {}
        self.author_collision: dict[str, bool] = {}
        self.advisor_collision: dict[str, bool] = {}

    def reset_author_collision(self):
        self.author_collision = {}

    def reset_advisor_collision(self):
        self.advisor_collision = {}

    def rand_select_and_remove(self, categories: list[str]) -> Submission | None:
        if not self.available_submissions:
            return None
        available: dict[str, dict[str, int]] = {}
        collision = False
        for label, item in self.available_submissions.items():
            # check if the author has a time collision
            if item.advisor.name in self.advisor_collision:
                # Debug.print(f"Skipping {item.title} by {item.advisor.name} due to advisor collision")
                collision = True
                continue
            if item.author.name in self.author_collision:
                # Debug.print(f"Skipping {item.title} by {item.author.name} due to time collision")
                collision = True
                continue
            available[label] = self.cat_dict.get(label, {})
        if not available and collision:
            print(Color.red("No available submissions without author collision, run the script again"))
            return None
        label = rand_select(categories, available)
        item = self.available_submissions[label]
        del self.available_submissions[label]
        self.author_collision[item.author.name] = True
        self.advisor_collision[item.advisor.name] = True
        return item

    @staticmethod
    def pad(s: str, width: int) -> str:
        if len(s) >= width:
            return s[:width]
        return s + " " * (width - len(s))

    def allocate_session(self, session_id: str, categories: list[str]):
        self.session_cat[session_id] = categories
        self.reset_advisor_collision()
        print(f"Sessao {Color.green(session_id)} categorias: {Color.green(', '.join(categories))}")
        for _ in range(self.papers_per_session):
            item = self.rand_select_and_remove(categories)
            if item is not None:
                self.results[session_id] = self.results.get(session_id, []) + [item]
                print(f"  {self.pad(item.title, 100)} - {Color.yellow(fcat(self.cat_dict[item.label]))}")

def run_allocation(submissions: dict[str, Submission], cat_dict: dict[str, dict[str, int]]) -> SessionAllocation:
    filtered: dict[str, Submission] = {}
    for label, sub in submissions.items():
        if sub.homologated:
            filtered[label] = sub

    slot_qtd = 8
    room_qtd = 7
    papers_per_secstion = 4
    allocator = SessionAllocation(papers_per_session=papers_per_secstion, rooms=room_qtd, slots=slot_qtd)
    allocator.available_submissions = filtered
    allocator.cat_dict = cat_dict
    for slot in range(slot_qtd):
        allocator.reset_author_collision()
        for room in range(room_qtd):
            room_id = chr(ord('A') + room)
            session_id = f"{room_id}{slot+1}"
            if room_id == 'A':
                categories = ["exatas"]
                allocator.allocate_session(session_id, categories)
            elif room_id == 'B':
                categories = ["design"]
                allocator.allocate_session(session_id, categories)
            elif room_id == 'C':
                categories = ["humanas"]
                allocator.allocate_session(session_id, categories)
            elif room_id == 'D':
                categories = ["tecnologia", "exatas"]
                allocator.allocate_session(session_id, categories)
            elif room_id == 'E':
                categories = ["tecnologia", "exatas"]
                allocator.allocate_session(session_id, categories)
            elif room_id == 'F':
                categories = ["tecnologia", "design"]
                allocator.allocate_session(session_id, categories)
            elif room_id == 'G':
                categories = ["tecnologia", "humanas"]
                allocator.allocate_session(session_id, categories)
    return allocator
    
def print_results(allocator: SessionAllocation):
    for session, subs in allocator.results.items():
        categories = allocator.session_cat.get(session, [])
        print(f"Sessao {session} categorias: {Color.green(', '.join(categories))}")
        for sub in subs:
            print(sub)
        print("")

def try_allocate(submissions: dict[str, Submission], cat_dict: dict[str, dict[str, int]]) -> SessionAllocation | None:
    for _ in range(1):
        allocation = run_allocation(submissions, cat_dict)
        if len(allocation.available_submissions) == 0:
            print_results(allocation)

            break
        else:
            print("Allocation not realized without leftover submissions")
            for sub in allocation.available_submissions.values():
                print(sub)

def load_json_keys(filepath: str) -> list[str]:
    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)
    return list(data.keys())

def main():
    parser = argparse.ArgumentParser(description="Ferramenta para processar submissões.")
    parser.add_argument("--sub", type=str, required=True, help="Caminho para o arquivo CSV de entrada.")
    parser.add_argument("--cat", type=str, required=True, help="Caminho para o arquivo JSON com as categorias.")
    parser.add_argument("--files", required=True, type=str, nargs="+", help="Diretório contendo os arquivos de submissão.")
    parser.add_argument("--alocate", action="store_true", help="Tentar alocar as submissões em sessões.")
    parser.add_argument("--evaluate", action="store_true", help="Avaliar as submissões.")

    args = parser.parse_args()
    llm_list = LLMData.load_multiple_from_files(args.files)
    cat_keys = load_json_keys(args.cat)
    cat_dict: dict[str, dict[str, int]] = {}
    for label, llm_data in llm_list.items():
        item = {}
        for cat in cat_keys:
            item[cat] = llm_data.categories_scores.get(cat, 0)
        cat_dict[label] = item
    submissions = Submission.load_from_csv(args.sub)
    if args.evaluate:
        absolute_count(cat_dict)
        normalized_count(cat_dict)
        categorical_count(cat_dict)
    
    if args.alocate:
        try_allocate(submissions, cat_dict)
    
if __name__ == "__main__":
    main()
