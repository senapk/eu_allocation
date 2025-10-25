import requests, json

prompt = "Liste cinco palavras-chave sobre aprendizado de máquina."

resp = requests.post(
    "http://localhost:11434/api/generate",
    json={"model": "llama3.2:3b", "prompt": prompt},
    stream=True
)

for line in resp.iter_lines():
    if line:
        print(json.loads(line).get("response", ""), end="")
