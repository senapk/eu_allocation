import json
from openai import OpenAI

def fazer_match(keywords: list[str], categories: dict[str, str]) -> dict[str, int] | None:
    # --- Configuração do Cliente OpenAI ---
    # A chave deve estar em OPENAI_API_KEY
    try:
        client = OpenAI()
    except Exception as e:
            print("Erro ao inicializar o cliente OpenAI. Verifique a variável 'OPENAI_API_KEY'.")
            print(f"Detalhes: {e}")
            print("Cliente OpenAI não inicializado.")
            return None

    # --- Monta prompt ---
    keywords_str = ", ".join(keywords)

    category_descriptions = "\n".join([
        f"- **{cat}**: {desc}"
        for cat, desc in categories.items()
    ])

    prompt = f"""
Você é um avaliador de afinidade. Analise as palavras-chave e atribua uma
pontuação de 0 a 10 para cada categoria.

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
Sem explicações, sem texto extra.
"""

    try:
        response = client.chat.completions.create(
            model="gpt-4.1-mini",
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"}
        )

        raw = response.choices[0].message.content
        data = json.loads(raw)

        # garante inteiros válidos
        result = {}
        for key in categories.keys():
            try:
                v = int(data.get(key, 0))
            except:
                v = 0
            v = max(0, min(10, v))  # clamp
            result[key] = v

        return result

    except Exception as e:
        print("Erro na chamada ao GPT:", e)
        return None
