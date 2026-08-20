import argparse
import csv
from submission import Submission
import random
import re
from llm_data import LLMData
from text import Color
import json
import random



def fcat(item: dict[str, int]) -> str:
    sorted_cats = sorted(item.items(), key=lambda x: x[1], reverse=True)[:5]
    return ", ".join([f"{f"{cat:<8}"[:5].replace(" ", "_")}({str(score).replace("10", "*")})" for cat, score in sorted_cats if score > 0])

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
        # number_count[category[2][0]] += 1

    multiplier = 2
    print("Number")
    total_items_count = 0
    for key, value in number_count.items():
        total_items_count += value
    for key, value in number_count.items():
        print(f"  {key:<8} {value/2:>5.2f} ({(value/(total_items_count))*100:.2f}%)")
    print("Total", f"{total_items_count}")
    return number_count

class Room:
    def __init__(self, id: str, categories: list[str], capacity: int):
        self.id = id
        self.categories = categories
        self.capacity = capacity
        self.submissions: list[Submission] = []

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
    # pesos = [1/(i+1) for i in range(len(sorted_list))]
    N = len(sorted_list)
    pesos = [N - i for i in range(N)]
    escolhido = random.choices(sorted_list, weights=pesos, k=1)[0]
    return escolhido.label

class SessionAllocation:
    def __init__(self):
        self.available_submissions: dict[str, Submission] = {}
        self.cat_dict: dict[str, dict[str, int]] = {}
        self.author_collision: dict[str, bool] = {}
        self.advisor_collision: dict[str, bool] = {}
        self.rooms: dict[str, Room] = {}
    
    def get_room(self, id_room: str) -> Room:
        if not id_room in self.rooms:
            raise ValueError(f"Room {id_room} not found")
        return self.rooms[id_room]

    def set_author_collision(self, id_session_list: list[str]):
        self.author_collision = {}
        for id_session in id_session_list:
            for item in self.get_room(id_session).submissions:
                self.author_collision[item.author.name] = True

    def set_advisor_collision(self, id_session) -> None:
        self.advisor_collision = {}
        for item in self.get_room(id_session).submissions:
            self.advisor_collision[item.advisor.name] = True

    def rand_select_and_remove(self, categories: list[str]) -> Submission | None:
        if not self.available_submissions:
            return None
        available: dict[str, dict[str, int]] = {}
        collision = False
        for label, item in self.available_submissions.items():
            # check if the author has a time collision
            if item.advisor.name in self.advisor_collision:
                # print(f"Skipping {item.title} by {item.advisor.name} due to advisor collision")
                collision = True
                continue
            if item.author.name in self.author_collision:
                # print(f"Skipping {item.title} by {item.author.name} due to time collision")
                collision = True
                continue
            available[label] = self.cat_dict.get(label, {})
        if not available and collision:
            print(Color.red("No available submissions without author collision, run the script again"))
            return None
        print(f"Available submissions for categories {categories}: {len(available)}")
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

    def get_categories(self, session_id: str):
        return self.get_room(session_id).categories

    def try_allocate_to_session(self, session_id: str) -> bool:
        categories = self.get_categories(session_id)
        item = self.rand_select_and_remove(categories)
        if item is not None:
            self.get_room(session_id).submissions.append(item)
            print(f"Allocated to session {session_id}: {item}")
            # print(f"  {self.pad(item.title, 100)} - {Color.yellow(fcat(self.cat_dict[item.label]))}")
            return True
        return False
    
    def print_results(self):
        sorted_sessions = sorted(self.rooms.keys(), key=lambda x: (x[1], x[0]))
        for session in sorted_sessions:
            categories = self.get_categories(session)
            print(f"Sessão {session}: {Color.green(labels.get(tuple(categories), 'Outros'))}")
            for sub in self.get_room(session).submissions:
                # print(f"  {sub} - {Color.yellow(fcat(self.cat_dict[sub.label]))}")
                print(f" - {sub.short()}")

                # print(f"  {self.pad(sub.title, 100)} - {Color.yellow(fcat(self.cat_dict[sub.label]))}")

            print("")

    def save_as_csv(self, filepath: str):
        sorted_sessions = sorted(self.rooms.keys())
        with open(filepath, "w", encoding="utf-8", newline='') as f:
            writer = csv.writer(f, delimiter=',')
            writer.writerow(["Sessao", "Categoria", "Label", "Titulo", "Autor", "Orientador", "Scores"])
            for session in sorted_sessions:
                categories = self.get_categories(session)
                for sub in self.get_room(session).submissions:
                    scores = fcat(self.cat_dict[sub.label])
                    categories_label = labels.get(tuple(categories), "Outros")
                    writer.writerow([session, categories_label, sub.label, sub.title, sub.author.name, sub.advisor.name, scores])
            

    def room_score(self, room_id: str) -> int:
        score = 0
        categories = self.get_room(room_id).categories
        for session_id, room in self.rooms.items():
            if session_id != room_id:
                continue
            for sub in room.submissions:
                for cat in categories:
                    v = self.cat_dict.get(sub.label, {}).get(cat, 0)
                    score += v * v
        return score

    def collide(self, session_id: str, sub: Submission) -> bool:
        author_collision: dict[str, bool] = {}
        advisor_collision: dict[str, bool] = {}
        for item in self.get_room(session_id).submissions:
            advisor_collision[item.advisor.name] = True
        slot = session_id[0]
        slot_sessions = [sid for sid in self.rooms.keys() if sid[0] == slot]
        for sid in slot_sessions:
            for item in self.get_room(sid).submissions:
                author_collision[item.author.name] = True
        if sub.advisor.name in advisor_collision or sub.author.name in author_collision:
            return True
        return False

    def try_improve(self) -> bool:
        # select two random sessions
        sessions = list(self.rooms.keys())
        s1, s2 = random.sample(sessions, 2)
        subs1 = self.get_room(s1).submissions
        subs2 = self.get_room(s2).submissions
        # select a random submission from each session
        sub1 = random.choice(subs1)
        sub2 = random.choice(subs2)
        # check if swapping them improves the total score
        room1 = int(s1[1])
        room2 = int(s2[1])
        if self.get_room(s1).categories ==  self.get_room(s2).categories:
            return False
        current_score = self.room_score(s1) + self.room_score(s2)
        # swap
        subs1.remove(sub1)
        subs2.remove(sub2)
        if self.collide(s1, sub2) or self.collide(s2, sub1): 
            # revert swap
            subs1.append(sub1)
            subs2.append(sub2)
            return False
        subs1.append(sub2)
        subs2.append(sub1)
        new_score = self.room_score(s1) + self.room_score(s2)
        if new_score <= current_score:
            # revert swap
            subs1.remove(sub2)
            subs2.remove(sub1)
            subs1.append(sub1)
            subs2.append(sub2)
            return False
        print(f"Improved score from {current_score} to {new_score} by swapping {sub1.title} and {sub2.title}")
        return True

def filter_disabled(submissions: dict[str, Submission]) -> dict[str, Submission]:
    filtered: dict[str, Submission] = {}
    for label, sub in submissions.items():
        if len(sub.revisions) == 0:
            print(f"Skipping subm with no revisions: {sub}")
            continue
        n_reprovations = 0
        for status in sub.revisions.values():
            if status == Submission.Status.REPROVADO:
                n_reprovations += 1
        if n_reprovations > 1:
            print(f"Skipping subm with > 1 {Color.red('reprov ')} : {sub}")
            continue
        if not sub.homologated and not sub.final_version:
            print(f"Skipping not homologated subm  : {sub}")
            continue
        filtered[label] = sub
    return filtered


theory = ["theory"]
infra = ["so", "net", "infra", "robotics"]
ai = ["graphics", "ai", "db"]
software = ["software"]
services = ["services"]
business = ["business"]
design = ["design"]
human = ["human"]

labels: dict[tuple[str, ...], str] = {
    tuple(infra): "Infraestrutura",
    tuple(ai): "Inteligência Artificial e Dados",
    tuple(software): "Engenharia de Software",
    tuple(services): "Serviços de TI",
    tuple(theory): "Teoria da Computação e Algoritmos",
    tuple(design): "Design e UX",
    tuple(human): "IHC e Sociedade",
    tuple(business): "Negócios e Gestão de TI",
}

def run_allocation(submissions: dict[str, Submission], cat_dict: dict[str, dict[str, int]]) -> SessionAllocation | None:
    allocator = SessionAllocation()
    allocator.available_submissions = submissions.copy()
    allocator.cat_dict = cat_dict
            


    v = 8 # papers per session
    rooms = [
        Room("B1", infra, v), Room("B2", ai, v), Room("B3", software, v), Room("B4", services, v + 1), Room("B5", theory, v + 1), Room("B6", design, v), Room("B7", human, v),
        Room("D1", infra, v), Room("D2", ai, v), Room("D3", software, v), Room("D4", services, v), Room("D5", theory, v), Room("D6", design, v), Room("D7", human, v),
        Room("A1", infra, v), Room("A2", ai, v), Room("A3", software, v), Room("A4", services, v), Room("A5", business, v), Room("A6", design, v), Room("A7", human, v),
        Room("C1", infra, v), Room("C2", ai, v), Room("C3", software, v), Room("C4", services, v), Room("C5", business, v), Room("C6", design, v), Room("C7", human, v),
    ]
    total_space = 0
    for room in rooms:
        allocator.rooms[room.id] = room
        total_space += room.capacity

    if len(allocator.available_submissions) > total_space:
        print(Color.red("Not enough sessions to allocate all submissions"))
        return None

    available_sessions: list[str] = list(allocator.rooms.keys())
    time_slots: dict[str, list[str]] = {}
    for session_id in allocator.rooms.keys():
        slot = session_id[0]
        if slot not in time_slots:
            time_slots[slot] = []
        time_slots[slot].append(session_id)

    unable_count = 0
    while allocator.available_submissions:
        print(f"Submissions left: {len(allocator.available_submissions)}")
        choose_session = random.choice(available_sessions)
        allocator.set_advisor_collision(choose_session)
        allocator.set_author_collision(time_slots[choose_session[0]])
        if not allocator.try_allocate_to_session(choose_session):
            unable_count += 1
            if unable_count >= 10:
                print("Unable to allocate more submissions without collisions.")
                return None
        room = allocator.get_room(choose_session)
        if len(room.submissions) >= room.capacity:
            print(f"Closing session {choose_session} for having {len(room.submissions)} submissions.")
            available_sessions.remove(choose_session)
    return allocator

def try_allocate(submissions: dict[str, Submission], cat_dict: dict[str, dict[str, int]]) -> SessionAllocation | None:
    filtered_submissions = filter_disabled(submissions)
    for _ in range(10):
        allocation = run_allocation(filtered_submissions, cat_dict)
        if allocation is None:
            continue
        if len(allocation.available_submissions) == 0:
            allocation.print_results()
            return allocation
        else:
            print("Allocation not realized without leftover submissions")
            for sub in allocation.available_submissions.values():
                print(sub)
            return None

def load_json_keys(filepath: str) -> list[str]:
    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)
    return list(data.keys())

def main():
    parser = argparse.ArgumentParser(description="Ferramenta para processar submissões.")
    parser.add_argument("--sub", type=str, required=True, help="Caminho para o arquivo CSV de entrada.")
    parser.add_argument("--cat", type=str, required=True, help="Caminho para o arquivo JSON com as categorias.")
    parser.add_argument("--files", required=True, type=str, nargs="+", help="Diretório contendo os arquivos de submissão.")
    parser.add_argument("--allocate", type=str, help="Tentar alocar as submissões em sessões.")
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
    
    if args.allocate:
        allocation = try_allocate(submissions, cat_dict)
        if allocation is None:
            print("Failed to allocate sessions without leftover submissions.")
            return
        improve_count = 0
        total = 100000
        for i in range(total):
            print(f"Improvement attempt {i+1}/{total}, success so far: {improve_count}", end="\r")
            if allocation.try_improve():
                improve_count += 1
        print("")
        allocation.print_results()
        print(f"Number of improvements made: {improve_count}")
        allocation.save_as_csv(args.allocate)

    
if __name__ == "__main__":
    main()
