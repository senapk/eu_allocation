from openai import OpenAI
import argparse
import json
from llm_data import LLMData
import os

client = OpenAI()  # usa OPENAI_API_KEY do ambiente


def get_keywords(content: str, qtd: int) -> list[str]:
    prompt = f"""
Extraia exatamente {qtd} keywords que representem
as áreas de conhecimento abordadas no texto. Priorize ordem de importância
(decrescente).  
-- INSTRUÇÃO FINAL:
Retorne APENAS um JSON com lista de strings, nenhum texto extra, nem explicação no seguinte formato:
[
    "keyword1",
    "keyword2",
    ...
    "keyword{qtd}"
]
---

Texto:
{content}
"""

    response = client.chat.completions.create(
        model="gpt-4.1-mini",  # ou outro modelo disponível
        messages=[{"role": "user", "content": prompt}],
        temperature=0
    )

    raw = response.choices[0].message.content.strip()

    try:
        data = json.loads(raw)
        if isinstance(data, list):
            return data
    except Exception:
        pass

    raise ValueError(f"Resposta inesperada do modelo: {raw}")


# Exemplo:
if __name__ == "__main__":
    
    parser = argparse.ArgumentParser(description="Extrai keywords de um texto usando LLM.")
    parser.add_argument("--files", type=str, nargs="+", required=True, help="Caminho para o arquivo de texto.")
    parser.add_argument("--qtd", type=int, default=10, help="Quantidade de keywords a extrair.")
    parser.add_argument("--version", type=int, default=1, help="Versão das keywords.")
    args = parser.parse_args()

    for i, file in enumerate(args.files):
        with open(file, "r", encoding="utf-8") as f:
            content = f.read()
        json_file = file.replace(".txt", ".json")
        llm_data = LLMData().load_from_file(json_file, force=True)
        if llm_data.keywords_version == args.version:
            print(f"{i}/{len(args.files)} Arquivo {json_file} já está na versão {args.version}, pulando.")
            continue
        keywords = get_keywords(content, args.qtd)
        llm_data.keywords = keywords
        llm_data.keywords_version = args.version
        llm_data.save_to_file(json_file)
        print(f"{i}/{len(args.files)} Salvo {json_file} com {len(keywords)} keywords.")
