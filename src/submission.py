from __future__ import annotations
import argparse
from typing import Any
import csv
import enum
import json
import tempfile

# Carrega o arquivo de csv exportado pelo Contest em uma lista de objetos Submission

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
        self.name = name.strip()
        self.email = email.strip(">").strip()
        return self

class Submission:
    class Values(enum.Enum):
        EMPTY = "vazio"
        SIMPLE = "Resumo Simples"
        EXPANDED = "Resumo Expandido"
        SIM = "SIM"
        NAO = "NÃO"
    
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
        tipo = "tipoSubmissao"
        orientador = "orientador"
        modalidade = "modalidadeSubmissao"
        homologado = "homologado"
        data_homologacao = "dataHomologacao"
        ultimo_update = "dataUltimaAtualizacao"
        nome_trilha = "nomeTrilha"
        autor = "autor"
        coautores = "coautores"
        orientador = "orientador"
        revisores = "revisores"

    def __init__(self):
        self.label: str = ""
        self.title: str = ""
        self.type: Submission.Values = Submission.Values.EMPTY
        self.homologated: bool = False
        self.author: Person = Person()
        self.coauthors: dict[str, Person] = {}
        self.advisor: Person = Person()
    
    def set_from_dict(self, data: dict[str, Any]):
        self.label = data.get(Submission.Keys.label, "")
        self.title = data.get(Submission.Keys.titulo, "")
        stype_str = data.get(Submission.Keys.tipo, "vazio")
        self.type = Submission.Values(stype_str) if stype_str in Submission.Values._value2member_map_ else Submission.Values.EMPTY
        self.author = Person().set_data(data.get(Submission.Keys.autor, ""))
        coauthors_data = data.get(Submission.Keys.coautores, "")
        coauthors_list = coauthors_data.split(";") if coauthors_data else []
        homologated = data.get(Submission.Keys.homologado, Submission.Values.NAO.value)
        self.homologated = homologated == Submission.Values.SIM.value
        self.coauthors = {}
        self.advisor = Person().set_data(data.get(Submission.Keys.orientador, ""))
        for coauthor_str in coauthors_list:
            coauthor = Person().set_data(coauthor_str)
            if coauthor.email == self.advisor.email:
                continue
            self.coauthors[coauthor.email] = coauthor
        return self

    def get_dict(self) -> dict[str, Any]:
        return {
            Submission.Keys.label: self.label,
            Submission.Keys.titulo: self.title,
            Submission.Keys.tipo: self.type.value,
            Submission.Keys.homologado: self.homologated,
            Submission.Keys.autor: f"{self.author.name} <{self.author.email}>",
            Submission.Keys.coautores: [f"{c.name} <{c.email}>" for c in self.coauthors.values()],
            Submission.Keys.orientador: f"{self.advisor.name} <{self.advisor.email}>",
        }
    
    def save_to_file(self, filepath: str):
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(self.get_dict(), f, ensure_ascii=False, indent=4)

def fix_csv(input_csv: str):
    temp_path = tempfile.NamedTemporaryFile(delete=False, suffix=".csv").name
    with open(input_csv, "r", encoding="utf-8") as infile, open(temp_path, "w", encoding="utf-8", newline='') as outfile:
        reader = csv.reader(infile)
        writer = csv.writer(outfile)
        for row in reader:
            fixed_row = [field.replace('\n', ' ').replace('\r', ' ') for field in row]
            writer.writerow(fixed_row)
    print(f"Fixed CSV saved to {temp_path}")
    return temp_path

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Process submission CSV file.")
    parser.add_argument("input_csv", type=str, help="Path to the input CSV file.")
    parser.add_argument("--json", "-j", action="store_true", help="Output submissions in JSON format.")
    parser.add_argument("--output_json", "-o", type=str, help="Path to the output JSON file.")
    parser.add_argument("--authors", "-a", action="store_true", help="Output only authors' emails.")
    parser.add_argument("--advisors", "-d", action="store_true", help="Output only advisors' emails.")
    parser.add_argument("--math", "-m", action="store_true", help="Output only math submissions.")
    parser.add_argument("--fix", "-f", action="store_true", help="Fix csv removing line breaks.")
    args = parser.parse_args()

    if args.fix:
        args.input_csv = fix_csv(args.input_csv)

    submissions = Submission.load_from_csv(args.input_csv)
    
        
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

    if args.json:
        if args.output_json:
            path = args.output_json
        else:
            path = tempfile.NamedTemporaryFile(delete=False, suffix=".json").name

        with open(path, "w", encoding="utf-8") as f:
            json.dump({label: sub.get_dict() for label, sub in submissions.items()}, f, ensure_ascii=False, indent=4)

            print(f"Submissions saved to {path}")