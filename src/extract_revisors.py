import csv
import json
import argparse

parser = argparse.ArgumentParser(description="Extract revisors from CSV file")
parser.add_argument("--csv", "-c", type=str, required=True, help="CSV file")
parser.add_argument("--json", "-j", type=str, required=True, help="JSON file")
args = parser.parse_args()

revisors: dict[str, str] = {}
with open(args.csv, "r", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for row in reader:
        values = [row[x] for x in row.keys() if x.startswith("field") and row[x].strip() != ""]
        revisors[row["name"]] = ", ".join(values)

with open(args.json, "w", encoding="utf-8") as f:
    json.dump(revisors, f, indent=4, ensure_ascii=False)
    
