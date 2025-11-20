import json
from openai import OpenAI
from llm import LLM

class GPT(LLM):

    def get_client(self) -> OpenAI:
        try:
            return OpenAI()
        except Exception as e:
            raise Exception("Erro ao inicializar o cliente OpenAI. Verifique a variável 'OPENAI_API_KEY'.")
                

    def run_prompt(self, prompt: str) -> str:
        client = self.get_client()
        response = client.chat.completions.create(
            model="gpt-4.1-mini",  # ou outro modelo disponível
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
            temperature=0
        )
        try:
            raw = response.choices[0].message.content
            if raw is None:
                raise Exception("Resposta vazia do modelo GPT.")
            return raw
        except Exception as e:
            raise Exception("Erro ao obter resposta do modelo GPT.") from e

    def get_keywords(self, content: str, qtd: int) -> list[str]:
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

        raw = self.run_prompt(prompt)

        try:
            data = json.loads(raw)
            if isinstance(data, list):
                return data
        except Exception:
            print("Erro ao analisar resposta JSON para keywords:")
            print(raw)
        raise ValueError(f"Resposta inesperada do modelo: {raw}")

    def score_match(self, keywords: list[str], categories: dict[str, str]) -> dict[str, int] | None:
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
        raw = self.run_prompt(prompt)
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
