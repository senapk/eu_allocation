from __future__ import annotations
import argparse
from typing import Any
import csv
import enum
import json
import tempfile
import re
import unicodedata
import shutil

def yellow(text: str) -> str:
    return f"\033[93m{text}\033[0m"

def red(text: str) -> str:
    return f"\033[91m{text}\033[0m"

def green(text: str) -> str:
    return f"\033[92m{text}\033[0m"

# Carrega o arquivo de csv exportado pelo Contest em uma lista de objetos Submission

def str2slug(texto: str) -> str:
    texto_minusculo = texto.lower()
    normalizado = unicodedata.normalize('NFKD', texto_minusculo)
    texto_sem_acentos = normalizado.encode('ascii', 'ignore').decode('ascii')    
    return texto_sem_acentos

def fix_text(texto: str) -> str:
    texto = texto.lower()  # começa tudo em minúsculas
    # função auxiliar: capitaliza a letra após a pontuação
    def capitaliza(match):
        return match.group(1) + match.group(2).upper()
    # capitaliza início do texto
    texto = re.sub(r'^([a-z])', lambda m: m.group(1).upper(), texto)
    # capitaliza após ., !, ?, : 
    texto = re.sub(r'([\.!?:]\s*)([a-z])', capitaliza, texto)
    return texto

def fix_name(name: str):
    name = str2slug(name)
    parts = name.split(" ")
    output: list[str] = []
    for p in parts:
        if len(p) < 3:
            output.append(p.lower())
        else:
            output.append(p[0].upper() + p[1:].lower())
    return " ".join(output)

class Person:
    def __init__(self, name: str = "", email: str = ""):
        self.name: str = name
        self.email: str = email
    
    def set_data(self, data: str):
        args = data.split("<")
        if len(args) != 2:
            self.name = data.strip()
            self.email = ""
            return self
        name, email = args
        self.name = fix_name(name.strip())
        self.email = email.strip(">").strip()
        return self

class Submission:
    class Values(enum.Enum):
        EMPTY = "vazio"
        SIMPLE = "Resumo Simples"
        EXPANDED = "Resumo Expandido"
        SIM = "SIM"
        NAO = "NÃO"
        FINAL = "FINAL"
        PARCIAL = "PARCIAL"
    
    class Status(enum.Enum):
        VAZIO = "vazio"
        RESSALVAS = "RESSALVAS"
        APROVADO = "APROVADO"
        REPROVADO = "REPROVADO"
    
    @staticmethod
    def load_from_csv(filepath: str) -> dict[str, Submission]:
        submissions: dict[str, Submission] = {}
        with open(filepath, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                sub = Submission().set_from_dict(row)
                submissions[sub.label] = sub
        return submissions

    class Keys:
        label = "idTrabalho"
        titulo = "tituloTrabalho"
        status = "tipoSubmissao"
        orientador = "orientador"
        modalidade = "modalidadeSubmissao"
        homologado = "homologado"
        data_homologacao = "dataHomologacao"
        ultimo_update = "dataUltimaAtualizacao"
        trabalho_apresentado = "trabalhoApresentado"
        nome_trilha = "nomeTrilha"
        autor = "autor"
        coautores = "coautores"
        orientador = "orientador"
        bolsistas = "bolsistas"
        revisoes = "revisoes"
        final= "tipoSubmissao"
        nome_sessao = "nomeSessao"

    def __init__(self):
        self.label: str = ""
        self.title: str = ""
        self.status: Submission.Values = Submission.Values.EMPTY
        self.homologated: bool = False
        self.presented: bool = False
        self.author: Person = Person()
        self.coauthors: dict[str, Person] = {}
        self.bolsistas: dict[str, Person] = {}
        self.track_name: str = ""
        self.advisor: Person = Person()
        self.revisions: dict[Person, Submission.Status] = {}
        self.type: Submission.Values = Submission.Values.EMPTY
        self.final_version: bool = False
        self.nome_sessao: str = ""
    
    def load_revisions_from_str(self, revisions_str: str):
        self.revisions = {}
        if revisions_str == "":
            return
        for rev_str in revisions_str.split(";"):
            parts = rev_str.split("-")
            if len(parts) < 2:
                raise ValueError(f"Invalid reviewer format: {rev_str}")
            result = parts[0].strip().upper()
            person = Person().set_data("-".join(parts[1:]).strip())
            status = Submission.Status.VAZIO
            if result == Submission.Status.APROVADO.value:
                status = Submission.Status.APROVADO
            elif result == Submission.Status.REPROVADO.value:
                status  = Submission.Status.REPROVADO
            elif result == Submission.Status.RESSALVAS.value:
                status = Submission.Status.RESSALVAS
            else:
                status = Submission.Status.VAZIO
            self.revisions[person] = status
            # print(f"Loaded revision: {person.name} - {status.value}")
        
    def decode_multiple_authors(self, authors_str: str) -> dict[str, Person]:
        authors: dict[str, Person] = {}
        if authors_str == "":
            return authors
        for author_str in authors_str.split(";"):
            author = Person().set_data(author_str)
            authors[author.email] = author
        return authors
    
    def set_from_dict(self, data: dict[str, Any]):
        self.label = data.get(Submission.Keys.label, "")
        self.title = data.get(Submission.Keys.titulo, "")
        self.title = fix_text(self.title)
        self.track_name = data.get(Submission.Keys.nome_trilha, "")
        stype_str = data.get(Submission.Keys.modalidade, "vazio")
        self.type = Submission.Values(stype_str) if stype_str in Submission.Values._value2member_map_ else Submission.Values.EMPTY
        status = data.get(Submission.Keys.status, "vazio")
        self.status = Submission.Values(status) if status in Submission.Values._value2member_map_ else Submission.Values.EMPTY
        self.author = Person().set_data(data.get(Submission.Keys.autor, ""))
        homologated = data.get(Submission.Keys.homologado, Submission.Values.NAO.value)
        self.presented = data.get(Submission.Keys.trabalho_apresentado, Submission.Values.NAO.value) == Submission.Values.SIM.value
        self.load_revisions_from_str(data.get(Submission.Keys.revisoes, ""))
        self.homologated = homologated == Submission.Values.SIM.value
        self.final_version = data.get(Submission.Keys.final, Submission.Values.PARCIAL.value) == Submission.Values.FINAL.value
        self.coauthors = self.decode_multiple_authors(data.get(Submission.Keys.coautores, ""))
        self.advisor = Person().set_data(data.get(Submission.Keys.orientador, ""))
        self.bolsistas = self.decode_multiple_authors(data.get(Submission.Keys.bolsistas, ""))
        self.nome_sessao = data.get(Submission.Keys.nome_sessao, "")
        # if self.nome_sessao != "":
        #     self.nome_sessao = self.nome_sessao.split(" - ")[0].strip()
        return self

    def get_dict(self) -> dict[str, Any]:
        return {
            Submission.Keys.label: self.label,
            Submission.Keys.titulo: self.title,
            Submission.Keys.modalidade: self.type.value,
            Submission.Keys.revisoes: "; ".join([f"{rev.name} - {status.value}" for rev, status in self.revisions.items()]),
            Submission.Keys.nome_trilha: self.track_name,
            Submission.Keys.status: self.status.value,
            Submission.Keys.homologado: self.homologated,
            Submission.Keys.trabalho_apresentado: self.presented,
            Submission.Keys.final: Submission.Values.FINAL.value if self.final_version else Submission.Values.PARCIAL.value,
            Submission.Keys.autor: f"{self.author.name} <{self.author.email}>",
            Submission.Keys.coautores: [f"{c.name} <{c.email}>" for c in self.coauthors.values()],
            Submission.Keys.bolsistas: [f"{b.name} <{b.email}>" for b in self.bolsistas.values()],
            Submission.Keys.orientador: f"{self.advisor.name} <{self.advisor.email}>",
        }
    
    def short(self) -> str:
        def cut_type(s: str) -> str:
            return s.split(" ")[1]
        def cut_dots(s: str, count: int) -> str:
            if len(s) <= count:
                return f"{s:<{count}}"
            return s[:count - 1] + yellow("»")
            
        return (f"{cut_dots(self.title, 55)} [{cut_dots(self.author.name, 15)}]")


    def __str__(self):
        def cut_type(s: str) -> str:
            return s.split(" ")[1]
        def cut_dots(s: str, count: int) -> str:
            if len(s) <= count:
                return f"{s:<{count}}"
            return s[:count - 1] + yellow("»")
            
        return (f"{self.label}, {cut_dots(cut_type(self.type.value), 7)}, {cut_dots(self.author.name, 20)} [{cut_dots(self.advisor.name, 20)}] {cut_dots(self.title, 60)} ")
    
    def save_to_file(self, filepath: str):
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(self.get_dict(), f, ensure_ascii=False, indent=4)


def fix_csv(input_csv: str):
    def fix_field(field: str) -> str:
        field = field.replace('\n', ' ').replace('\r', ' ')
        if ";" in field:
            pieces = field.split(";")
            pieces = [piece.strip() for piece in pieces]
            # remove duplicate pieces
            seen = set()
            unique_pieces = []
            for piece in pieces:
                if piece not in seen:
                    seen.add(piece)
                    unique_pieces.append(piece)
            return "; ".join(unique_pieces)
        return field

    temp_path = tempfile.NamedTemporaryFile(delete=False, suffix=".csv").name
    with open(input_csv, "r", encoding="utf-8") as infile, open(temp_path, "w", encoding="utf-8", newline='') as outfile:
        reader = csv.reader(infile)
        writer = csv.writer(outfile)
        for row in reader:
            fixed_row = [fix_field(field) for field in row]
            
            writer.writerow(fixed_row)
    # copy temp_path back to input_csv if needed
    shutil.copy(temp_path, input_csv)
    print(f"Fixed CSV saved to {temp_path}")
    return temp_path

def show_allocation(submissions: dict[str, Submission]):
    session_dict: dict[str, list[Submission]] = {}
    for sub in submissions.values():
        if sub.nome_sessao == "":
            continue
        if sub.nome_sessao not in session_dict:
            session_dict[sub.nome_sessao] = []
        session_dict[sub.nome_sessao].append(sub)
    
    sorted_sessions = sorted(session_dict.keys(), key=lambda x: (x[1], x[0]))
    for session in sorted_sessions:
        print(green(f"Sessão: {session}"))
        for sub in session_dict[session]:
            print(f" - {sub.short()}")

def print_authors_with_more_than_one_submission(submissions: dict[str, Submission]):
    author_count: dict[str, list[Submission]] = {}
    for sub in submissions.values():
        if sub.author.name not in author_count:
            author_count[sub.author.name] = []
        author_count[sub.author.name].append(sub)
    
    for author, subs in author_count.items():
        if len(subs) > 1:
            print(f"Author: {author} has {len(subs)} submissions:")
            for sub in subs:
                print(sub)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Process submission CSV file.")
    parser.add_argument("--input", required=True, type=str, help="Path to the input CSV file.")
    parser.add_argument("--json", "-j", action="store_true", help="Output submissions in JSON format.")
    parser.add_argument("--output_json", "-o", type=str, help="Path to the output JSON file.")
    parser.add_argument("--authors", "-a", action="store_true", help="Output only authors' emails.")
    parser.add_argument("--advisors", "-d", action="store_true", help="Output only advisors' emails.")
    parser.add_argument("--math", "-m", action="store_true", help="Output only math submissions.")
    parser.add_argument("--fix", "-f", action="store_true", help="Fix csv removing line breaks.")
    parser.add_argument("--author_group", "-g", action="store_true", help="Print authors with more than one submission.")
    parser.add_argument("--show_allocation", "-s", action="store_true", help="Show allocation by session.")
    parser.add_argument("--presented", "-p", type=str, help="Generate csv file with presented submissions.")
    args = parser.parse_args()

    if args.fix:
        args.input_csv = fix_csv(args.input)

    submissions = Submission.load_from_csv(args.input)
    
    if args.show_allocation:
        show_allocation(submissions)
        
    output_mail: dict[str, str] = {}
    if args.authors:
        for sub in submissions.values():
            output_mail[sub.author.email] = sub.author.email
    if args.advisors:
        for sub in submissions.values():
            output_mail[sub.advisor.email] = sub.advisor.email
    if args.authors or args.advisors:
        for mail in output_mail.values():
            print(mail)

    if args.author_group:
        print_authors_with_more_than_one_submission(submissions)

    if args.presented:
        # trilha, autores, titulo, tipo
        with open(args.presented, "w", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["Trilha", "Autores", "Título", "Tipo"], delimiter=',')
            writer.writeheader()
            for sub in submissions.values():
                if sub.presented:
                    autores: list[str] = []
                    autores.append(sub.author.name) # autor principal
                    for coauthor in sub.coauthors.values():
                        if coauthor.name not in autores and coauthor.name != sub.advisor.name:
                            autores.append(coauthor.name)
                    for bolsista in sub.bolsistas.values():
                        if bolsista.name not in autores and bolsista.name != sub.advisor.name:
                            autores.append(bolsista.name)
                    autores.append(sub.advisor.name)
                    writer.writerow({
                        "Trilha": sub.track_name,
                        "Autores": ", ".join([a.upper() for a in autores]),
                        "Título": sub.title,
                        "Tipo": sub.type.value
                    })
                    print(f"Trilha: {sub.track_name}, Autores: {', '.join(autores)}, Título: {sub.title}, Tipo: {sub.type.value}")


    if args.json:
        if args.output_json:
            path = args.output_json
        else:
            path = tempfile.NamedTemporaryFile(delete=False, suffix=".json").name

        with open(path, "w", encoding="utf-8") as f:
            json.dump({label: sub.get_dict() for label, sub in submissions.items()}, f, ensure_ascii=False, indent=4)

            print(f"Submissions saved to {path}")