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
    return ", ".join([f"{f"{cat:<8}"[:5]}({str(score).replace("10", "✓")})" for cat, score in sorted_cats if score > 0])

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
    def __init__(self, papers_per_session: int):
        self.results: dict[str, list[Submission]] = {}
        self.papers_per_session = papers_per_session
        self.available_submissions: dict[str, Submission] = {}
        self.cat_dict: dict[str, dict[str, int]] = {}
        self.author_collision: dict[str, bool] = {}
        self.advisor_collision: dict[str, bool] = {}
        self.room_scores: dict[str, list[str]] = {}

    def set_author_collision(self, id_session_list: list[str]):
        self.author_collision = {}
        for id_session in id_session_list:
            for item in self.results.get(id_session, []):
                self.author_collision[item.author.name] = True

    def set_advisor_collision(self, id_session) -> None:
        self.advisor_collision = {}
        for item in self.results.get(id_session, []):
            self.advisor_collision[item.advisor.name] = True

    def rand_select_and_remove(self, categories: list[str]) -> Submission | None:
        if not self.available_submissions:
            return None
        available: dict[str, dict[str, int]] = {}
        collision = False
        for label, item in self.available_submissions.items():
            print(f"Checking submission {item.title} by {item.author.name} and advisor {item.advisor.name}")
            # check if the author has a time collision
            if item.advisor.name in self.advisor_collision:
                print(f"Skipping {item.title} by {item.advisor.name} due to advisor collision")
                collision = True
                continue
            if item.author.name in self.author_collision:
                print(f"Skipping {item.title} by {item.author.name} due to time collision")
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
        return self.room_scores.get(session_id, ["error"])

    def try_allocate_to_session(self, session_id: str) -> bool:
        categories = self.get_categories(session_id)
        item = self.rand_select_and_remove(categories)
        if item is not None:
            self.results[session_id] = self.results.get(session_id, []) + [item]
            print(f"Allocated to session {session_id}: {item}")
            # print(f"  {self.pad(item.title, 100)} - {Color.yellow(fcat(self.cat_dict[item.label]))}")
            return True
        return False
    
    def print_results(self):
        sorted_sessions = sorted(self.results.keys())
        for session in sorted_sessions:
            categories = self.get_categories(session)
            print(f"Sessao {session} categorias: {Color.green(', '.join(categories))}")
            for sub in self.results[session]:
                print(f"  {sub} - {Color.yellow(fcat(self.cat_dict[sub.label]))}")

                # print(f"  {self.pad(sub.title, 100)} - {Color.yellow(fcat(self.cat_dict[sub.label]))}")

            print("")

    def room_score(self, room: str) -> int:
        score = 0
        categories = self.room_scores.get(room, [])
        for session_id, subs in self.results.items():
            if session_id != room:
                continue
            for sub in subs:
                for cat in categories:
                    v = self.cat_dict.get(sub.label, {}).get(cat, 0)
                    score += v * v
        return score

    def collide(self, session_id: str, sub: Submission) -> bool:
        author_collision: dict[str, bool] = {}
        advisor_collision: dict[str, bool] = {}
        for item in self.results.get(session_id, []):
            advisor_collision[item.advisor.name] = True
        slot = session_id[0]
        slot_sessions = [sid for sid in self.results.keys() if sid[0] == slot]
        for sid in slot_sessions:
            for item in self.results.get(sid, []):
                author_collision[item.author.name] = True
        if sub.advisor.name in advisor_collision or sub.author.name in author_collision:
            return True
        return False

    def try_improve(self) -> bool:
        # select two random sessions
        sessions = list(self.results.keys())
        s1, s2 = random.sample(sessions, 2)
        subs1 = self.results[s1]
        subs2 = self.results[s2]
        # select a random submission from each session
        sub1 = random.choice(subs1)
        sub2 = random.choice(subs2)
        # check if swapping them improves the total score
        room1 = int(s1[1])
        room2 = int(s2[1])
        if self.room_scores.get(s1) ==  self.room_scores.get(s2):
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

def run_allocation(submissions: dict[str, Submission], cat_dict: dict[str, dict[str, int]]) -> SessionAllocation | None:
    papers_per_session = 8
    allocator = SessionAllocation(papers_per_session=papers_per_session)
    allocator.available_submissions = submissions.copy()
    allocator.cat_dict = cat_dict
            
    theory = ["theory"]
    infra = ["so", "net", "infra", "robotics"]
    ai = ["graphics", "ai", "db", "theory"]
    software = ["software"]
    services = ["services"]
    business = ["business"]
    design = ["design"]
    human = ["human"]

    allocator.room_scores = {
        "A1": infra, "A2": ai, "A3": software, "A4": services, "A5": business, "A6": design, "A7": human,
        "C1": infra, "C2": ai, "C3": software, "C4": services, "C5": business, "C6": design, "C7": human,
        "B1": infra, "B2": ai, "B3": software, "B4": services, "B5": business, "B6": design, "B7": human,
        "D1": infra, "D2": ai, "D3": software, "D4": services, "D5": business, "D6": design, "D7": human,
    }

    if len(allocator.available_submissions) > papers_per_session * len(allocator.room_scores):
        print(Color.red("Not enough sessions to allocate all submissions"))
        return None

    available_sessions: list[str] = list(allocator.room_scores.keys())
    time_slots: dict[str, list[str]] = {}
    for session_id in allocator.room_scores.keys():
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
        if len(allocator.results.get(choose_session, [])) >= papers_per_session:
            print(f"Closing session {choose_session} for having {len(allocator.results.get(choose_session, []))} submissions.")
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
    parser.add_argument("--allocate", action="store_true", help="Tentar alocar as submissões em sessões.")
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
        allocation.print_results()
        print(f"Number of improvements made: {improve_count}")

    
if __name__ == "__main__":
    main()
