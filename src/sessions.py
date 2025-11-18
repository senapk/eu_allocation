import argparse
import csv
from submission import Submission
import random
import re

def yellow(text: str) -> str:
    return f"\033[93m{text}\033[0m"

def red(text: str) -> str:
    return f"\033[91m{text}\033[0m"

def green(text: str) -> str:
    return f"\033[92m{text}\033[0m"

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

    def short(self):
        return f"exatas={self.exatas:>2}, tecno={self.tecnologia:>2}, design={self.design:>2}, humanas={self.humanas:>2}"


    def __str__(self):
        return f"label={self.label}, {self.short()}"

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


class Debug:
    enable: bool = True
    @staticmethod
    def print(text: str):
        if Debug.enable:
            print(text)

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

class SessionAllocation:
    def __init__(self, papers_per_session: int, rooms: int, slots: int):
        self.rooms = rooms
        self.slots = slots
        self.results: dict[str, list[Submission]] = {}
        self.session_cat: dict[str, list[str]] = {}
        self.papers_per_session = papers_per_session
        self.available_submissions: dict[str, Submission] = {}
        self.cat_dict: dict[str, Item] = {}
        self.author_collision: dict[str, bool] = {}
        self.advisor_collision: dict[str, bool] = {}

    def reset_author_collision(self):
        self.author_collision = {}

    def reset_advisor_collision(self):
        self.advisor_collision = {}

    def rand_select_and_remove(self, categories: list[str]) -> Submission | None:
        if not self.available_submissions:
            return None
        available: dict[str, Item] = {}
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
            available[label] = self.cat_dict.get(label, Item())
        if not available and collision:
            Debug.print(red("No available submissions without author collision, run the script again"))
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
        Debug.print(f"Sessao {green(session_id)} categorias: {green(', '.join(categories))}")
        for _ in range(self.papers_per_session):
            item = self.rand_select_and_remove(categories)
            if item is not None:
                self.results[session_id] = self.results.get(session_id, []) + [item]
                Debug.print(f"  {self.pad(item.title, 100)} - {yellow(self.cat_dict[item.label].short())}")

def run_allocation(submissions: dict[str, Submission], cat_dict: dict[str, Item]):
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
        print(f"Sessao {session} categorias: {green(', '.join(categories))}")
        for sub in subs:
            print(sub)
        print("")

def try_allocate(submissions: dict[str, Submission], cat_dict: dict[str, Item]) -> SessionAllocation | None:
    for _ in range(1):
        allocation = run_allocation(submissions, cat_dict)
        if len(allocation.available_submissions) == 0:
            print_results(allocation)

            break
        else:
            print("Allocation not realized without leftover submissions")
            for sub in allocation.available_submissions.values():
                print(sub)

def main():
    parser = argparse.ArgumentParser(description="Ferramenta para processar submissões.")
    parser.add_argument("cat_csv", type=str, help="Caminho para o arquivo CSV com as categorias.")
    parser.add_argument("submission_csv", type=str, help="Caminho para o arquivo CSV de entrada.")

    args = parser.parse_args()
    cat_dict = load_items(args.cat_csv)
    submissions = Submission.load_from_csv(args.submission_csv)
    try_allocate(submissions, cat_dict)
    
if __name__ == "__main__":
    main()
