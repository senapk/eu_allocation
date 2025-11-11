import argparse
import csv
import json
from math import ceil
import random

EXPANDIDO_LOAD = 3
HEADER_EXPANDIDO = "resumo expandido"
HEADER_SIMPLES = "resumo simples"
HEADER_TITULO = "titulo"
HEADER_ORIENTADOR = "orientador"
HEADER_TIPO = "tipo"
HEADER_LABEL = "label"
HEADER_HOMOLOGADO = "homologado"

APENAS_HOMOLOGADOS = True # marque como false para fazer simulação com todos e não apenas os homologados

import unicodedata

def str2slug(texto: str) -> str:
    """
    Converte uma string para minúsculas e remove acentos.
    
    Args:
        texto: A string de entrada.
    
    Returns:
        A string processada.
    """
    # 1. Converte a string para minúsculas
    texto_minusculo = texto.lower()
    
    # 2. Normaliza a string (decompõe caracteres acentuados)
    # 'NFKD' (Normalization Form KD) separa caracteres acentuados 
    # em seu caractere base e o acento (caractere de combinação).
    normalizado = unicodedata.normalize('NFKD', texto_minusculo)
    
    # 3. Codifica para 'ascii' e ignora caracteres que não podem ser representados
    # Isso remove os acentos (caracteres de combinação) e outros que não são ASCII.
    # Em seguida, decodifica de volta para string (unicode).
    texto_sem_acentos = normalizado.encode('ascii', 'ignore').decode('ascii')
    
    return texto_sem_acentos

class Revisor:
    def __init__(self, name: str):
        self.name = name
        self.assigned_submissions: list[Submission] = []

    def calc_load(self) -> int:
        load = 0
        for submission in self.assigned_submissions:
            if submission.stype == HEADER_EXPANDIDO:
                load += EXPANDIDO_LOAD
            elif submission.stype == HEADER_SIMPLES:
                load += 1
        return load

class Submission:
    def __init__(self, label: str, homologado: bool, title: str, stype: str, advisor: str):
        self.label = label
        self.title = title
        self.stype = stype
        self.advisor = advisor
        self.homologado: bool = homologado
        self.revisors_scores: dict[str, int] = {}
        self.sorted_revisors: list[str] = []
        self.mean_score: float | None = None
        self.revisors: dict[str, int] = {}  # revisor name -> score

def load_submissions(submission_csv: str) -> dict[str, Submission]:
    submissions = {}
    with open(submission_csv, newline="", encoding="utf-8") as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            label = row[HEADER_LABEL]
            if APENAS_HOMOLOGADOS and row[HEADER_HOMOLOGADO] != "sim":
                continue
            submissions[label] = Submission(
                label=label,
                homologado=row[HEADER_HOMOLOGADO] == "sim",
                title=row[HEADER_TITULO],
                stype=row[HEADER_TIPO],
                advisor=row[HEADER_ORIENTADOR],
            )
        
    return submissions

def insert_revisors_scores(submissions: dict[str, Submission], revisors_scores_csv: str) -> None:
    with open(revisors_scores_csv, newline="", encoding="utf-8") as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            label = row[HEADER_LABEL]
            if not label in submissions:
                continue
            for revisor, score_str in row.items():
                if revisor == HEADER_LABEL:
                    continue
                if str2slug(revisor) == str2slug(submissions[label].advisor):
                    continue  # Skip advisor

                score = int(score_str)
                if label in submissions:
                    submissions[label].revisors_scores[revisor] = score

            submissions[label].mean_score = (
                sum(submissions[label].revisors_scores.values()) /
                len(submissions[label].revisors_scores))
    
    # Sort revisors by score descending
    for submission in submissions.values():
        submission.sorted_revisors = sorted(
            submission.revisors_scores,
            key=lambda r: submission.revisors_scores[r],
            reverse=True,
        )


def calc_total_load(submissions: dict[str, Submission]) -> int:
    total_simples = 0
    total_expandido = 0
    for submission in submissions.values():
        if submission.stype == HEADER_EXPANDIDO:
            total_expandido += 1
        elif submission.stype == HEADER_SIMPLES:
            total_simples += 1
    print(f"Total Resumos Simples: {total_simples}")
    print(f"Total Resumos Expandidos: {total_expandido}")
    return total_simples + total_expandido * EXPANDIDO_LOAD

def load_revisors(revisors_scores_csv: str) -> dict[str, Revisor]:
    revisors = {}
    with open(revisors_scores_csv, newline="", encoding="utf-8") as csvfile:
        reader = csv.DictReader(csvfile)
        if reader.fieldnames is None:
            return revisors
        for revisor in reader.fieldnames:
            if revisor != HEADER_LABEL:
                revisors[revisor] = Revisor(name=revisor)
    return revisors

def allocate_revisors(sorted_submissions: list[Submission], revisors: dict[str, Revisor], max_load: int) -> None:
    step = 1
    for _ in range(2):
        for submission in sorted_submissions:
            if len(submission.revisors_scores) == 0:
                print(f"Nenhum revisor disponível para '{submission.title}'. Pulando...")
                continue
            assigned_count = 0
            score = 10 + step
            allowed: list[Revisor] = []
            while True:
                if assigned_count >= 2:
                    break  # Assigned enough revisors
                if len(allowed) == 0:
                    score -= step
                    allowed = [revisors[r] for r in submission.sorted_revisors
                            if (score >= submission.revisors_scores[r] >= score - step) and
                            r != submission.advisor and
                            r not in submission.revisors]
                    # sort allowed by calc_load
                    allowed = sorted(allowed, key=lambda r: r.calc_load())
                if score < 0 and len(allowed) == 0:
                    print(f"Não foi possível alocar revisores suficientes para '{submission.title}'.")
                    break  # No more revisors available
                if len(allowed) == 0:
                    continue
                revisor = allowed.pop(0)
                revisor_name = revisor.name
                submission_load = EXPANDIDO_LOAD if submission.stype == HEADER_EXPANDIDO else 1
                if revisor.calc_load() + submission_load > max_load:
                    continue  # Skip if revisor is at max load
                revisor.assigned_submissions.append(submission)
                submission.revisors[revisor_name] = submission.revisors_scores[revisor_name]
                break  # Move to next submission

def allocate_revisors2(submissions: dict[str, Submission], revisors: dict[str, Revisor], max_load: int) -> None:
    for submission in submissions.values():
        if len(submission.revisors_scores) == 0:
            print(f"Nenhum revisor disponível para '{submission.title}'. Pulando...")
            continue
        assigned_count = 0
        score = 12
        allowed: list[Revisor] = []
        while True:
            if assigned_count >= 2:
                break  # Assigned enough revisors
            if len(allowed) == 0:
                score -= 2
                allowed = [revisors[r] for r in submission.sorted_revisors
                           if (submission.revisors_scores[r] == score or submission.revisors_scores[r] == score  - 1) and
                           r != submission.advisor and
                           r not in submission.revisors]
                # sort allowed by calc_load
                allowed = sorted(allowed, key=lambda r: r.calc_load())
            if score < 0:
                print(f"Não foi possível alocar revisores suficientes para '{submission.title}'.")
                break  # No more revisors available
            if len(allowed) == 0:
                continue
            revisor = allowed.pop(0)
            revisor_name = revisor.name
            submission_load = EXPANDIDO_LOAD if submission.stype == HEADER_EXPANDIDO else 1
            if revisor.calc_load() + submission_load > max_load:
                continue  # Skip if revisor is at max load
            revisor.assigned_submissions.append(submission)
            submission.revisors[revisor_name] = submission.revisors_scores[revisor_name]
            assigned_count += 1


def rebalance(revisors: dict[str, Revisor], mean_load: float) -> None:
    distance = 1
    lower_score_threshold = 4

    below_mean = [r for r in revisors.values() if r.calc_load() < mean_load - distance]
    for revisor in below_mean:
        # print(f"Revisor abaixo da média: {revisor.name}")
        others: list[Revisor] = [x for x in revisors.values()]
        for other_revisor in others:
            if other_revisor == revisor:
                continue
            if other_revisor.calc_load() < mean_load:
                continue
            
            for submission in other_revisor.assigned_submissions:
                if other_revisor.name in submission.revisors:
                    continue  # Already assigned to this revisor
                if submission.stype == HEADER_EXPANDIDO:
                    continue  # Only move simples
                if (submission.advisor == revisor.name):
                    continue  # Can't assign advisor
                if submission.revisors_scores[revisor.name] < lower_score_threshold:
                    continue  # Revisor score too low
                # Move submission
                other_revisor.assigned_submissions.remove(submission)
                revisor.assigned_submissions.append(submission)
                submission.revisors.pop(other_revisor.name)
                submission.revisors[revisor.name] = submission.revisors_scores[revisor.name]
                break
            if revisor.calc_load() >= mean_load - distance:
                break

def print_submissions_scores(submissions: dict[str, Submission]) -> None:
    title_limit = 70
    name_limit = 15
    score_sum = 0
    score_count = 0
    for submission in submissions.values():
        title = submission.title if len(submission.title) < title_limit else submission.title[:title_limit - 3] + "..."
        if len(submission.revisors) == 0:
            continue
        print(f"'{title:<{title_limit}}' |", end=" ")
        for revisor, score in submission.revisors.items():
            score_sum += score
            score_count += 1
            revisor_name = revisor if len(revisor) < name_limit else revisor[:name_limit - 3] + "..."
            print(f"{revisor_name:<{name_limit}}: {score:>2}", end="; ")
        print()

    print(f"Média geral das pontuações dos revisores: {score_sum / score_count:.2f}")

def print_loads(revisors: dict[str, Revisor]) -> None:
    for revisor in sorted(revisors.values(), key=lambda r: r.name):
        load = revisor.calc_load()
        extended = len([s for s in revisor.assigned_submissions if s.stype == HEADER_EXPANDIDO])
        simple = len([s for s in revisor.assigned_submissions if s.stype == HEADER_SIMPLES])
        print(f"Carga final: {load:>2} | Resumos Expandidos: {extended} | Resumos Simples: {simple} | Revisor: {revisor.name}")

def print_deviation(revisors: dict[str, Revisor], mean_load: float) -> None:
    # print desvio padrão da carga dos revisores
    loads = [revisor.calc_load() for revisor in revisors.values()]
    mean_load = sum(loads) / len(loads)
    variance = sum((load - mean_load) ** 2 for load in loads) / len(loads)
    stddev = variance ** 0.5
    print(f"Desvio padrão da carga dos revisores: {stddev:.2f} unidades.")

def save_allocation_csv(submissions: dict[str, Submission], output_csv: str) -> None:
    with open(output_csv, mode="w", newline="", encoding="utf-8") as csvfile:
        fieldnames = [
            HEADER_LABEL,
            HEADER_TITULO,
            HEADER_TIPO,
            HEADER_ORIENTADOR,
            "revisor_1",
            "score_1",
            "revisor_2",
            "score_2",
        ]
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        for submission in submissions.values():
            row = {
                HEADER_LABEL: submission.label,
                HEADER_TITULO: submission.title,
                HEADER_TIPO: submission.stype,
                HEADER_ORIENTADOR: submission.advisor,
            }
            revisors = list(submission.revisors.items())
            if len(revisors) > 0:
                row["revisor_1"] = revisors[0][0]
                row["score_1"] = str(revisors[0][1])
            if len(revisors) > 1:
                row["revisor_2"] = revisors[1][0]
                row["score_2"] = str(revisors[1][1])
            writer.writerow(row)

def main():
    parser = argparse.ArgumentParser(description="Collect article data into a single CSV.")
    parser.add_argument("submission_csv", help="CSV file with submission data.")
    parser.add_argument("revisors_scores_csv", help="CSV file with revisors' scores.")
    parser.add_argument("-o", "--output_csv", help="Output CSV file for allocation results.", default="allocation.csv")
    args = parser.parse_args()

    submissions = load_submissions(args.submission_csv)
    insert_revisors_scores(submissions, args.revisors_scores_csv)

    total_load = calc_total_load(submissions)
    print(f"Total Load (in units): {total_load}")

    sorted_submissions = [s for s in submissions.values() if s.mean_score is not None]

    sorted_submissions = sorted(
        sorted_submissions,
        key=lambda s: (s.mean_score if s.mean_score is not None else 0) + (0 if s.stype == HEADER_EXPANDIDO else 10),
        reverse=False,
    )
    # for submission in sorted_submissions:
    #     mean = f"{submission.mean_score:.2f}" if submission.mean_score is not None else 'N/A'
    #     print(f"title: {submission.title} | mean {mean}")

    revisors = load_revisors(args.revisors_scores_csv)
    mean_load_per_revisor = total_load * 2 / len(revisors)

    print("Carga média por revisor será " + f"{mean_load_per_revisor} unidades.")

    allocate_revisors(sorted_submissions, revisors, ceil(mean_load_per_revisor) + 1)
    rebalance(revisors, mean_load_per_revisor)
    print_loads(revisors)
    print_deviation(revisors, mean_load_per_revisor)
    # print_submissions_scores(submissions)

    if args.output_csv:
        save_allocation_csv(submissions, args.output_csv)
    

if __name__ == "__main__":
    main()