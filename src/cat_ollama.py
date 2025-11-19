import requests
import json

def fazer_match(keywords: list[str], categories: dict[str, str]) -> dict[str, int] | None:
    OLLAMA_URL = "http://localhost:11434/api/generate"
    MODEL = "llama3.1:latest"   # troque se quiser outro modelo
    keywords_str = ", ".join(keywords)

    category_descriptions = "\n".join(
        f"- {cat}: {desc}"
        for cat, desc in categories.items()
    )

    prompt = f"""
Você é um avaliador de afinidade. Analise as palavras-chave e atribua uma pontuação de 0 a 10 para cada categoria.

Regras:
- 10 = afinidade máxima
- 5 = moderada
- 0 = nenhuma

---
PALAVRAS-CHAVE:
{keywords_str}

---
CATEGORIAS:
{category_descriptions}

---
INSTRUÇÃO FINAL:
Retorne APENAS um JSON com as chaves exatamente iguais às categorias e valores inteiros de 0 a 10.
Sem texto extra, sem explicações.
"""

    try:
        # chamada ao Ollama
        resp = requests.post(
            OLLAMA_URL,
            json={
                "model": MODEL,
                "prompt": prompt,
                "stream": False
            },
            timeout=120
        )

        data = resp.json()
        raw = data.get("response", "").strip()

        # tenta parsear o JSON
        parsed = json.loads(raw)

        # valida inteiros
        final = {}
        for key in categories.keys():
            try:
                v = int(parsed.get(key, 0))
            except:
                v = 0
            v = max(0, min(10, v))
            final[key] = v

        return final

    except Exception as e:
        print("Erro ao chamar o Ollama:", e)
        return None