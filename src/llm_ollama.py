from __future__ import annotations
import json
import re
import requests
from llm import LLM
import time
import textwrap

class OLLAMA(LLM):

    URL = "http://localhost:11434/api/generate"
    MODEL = "llama3.1:latest"   # troque se quiser outro modelo

    def run_prompt(self, prompt: str, timeout: int = 120) -> str:
        resp = requests.post(
            OLLAMA.URL,
            json={
                "model": OLLAMA.MODEL,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.0
                }
            },
            timeout=timeout
        )

        data = resp.json()
        raw = data.get("response", "").strip()
        if not raw:
            raise Exception("Resposta vazia do Ollama.")
        return raw

    # -------------------------------------------------------------
    # AUTO-CORREÇÃO DE JSON
    # -------------------------------------------------------------
    def _fix_json(self, raw: str):
        """
        Tenta extrair e consertar JSON parcialmente válido.
        Mantém agressividade moderada (não inventa chaves).
        """

        # 1) remover blocos ```json ... ```
        cleaned = re.sub(r"```.*?```", "", raw, flags=re.DOTALL).strip()

        # 2) tentar extrair JSON por maior bloco entre [ ... ] ou { ... }
        blocks = re.findall(r"(\{.*\}|\[.*\])", cleaned, flags=re.DOTALL)
        if blocks:
            cleaned = blocks[0]

        # 3) remover lixo antes/depois
        cleaned = cleaned.strip()

        # 4) corrigir vírgulas finais antes de ] ou }
        cleaned = re.sub(r",\s*([\]}])", r"\1", cleaned)

        # 5) tentar carregar direto
        try:
            return json.loads(cleaned)
        except Exception:
            pass

        # 6) correção de aspas simples
        try:
            return json.loads(cleaned.replace("'", '"'))
        except:
            pass

        # 7) fallback: retorna None, chamador lida com erro
        return None

    # -------------------------------------------------------------
    # MÉTODOS DE NEGÓCIO
    # -------------------------------------------------------------
    def get_keywords(self, content: str, qtd: int) -> list[str]:
        limit = 3000
        if len(content) > limit:
            content = content[:limit]  # limita tamanho para evitar erros
        prompt = textwrap.dedent(f"""
            Extraia exatamente {qtd} keywords que representem
            as áreas de conhecimento do texto.

            Ordene as keywords em ordem DECRESCENTE de importância no texto
            (a mais relevante primeiro).

            INSTRUÇÃO FINAL:
            Retorne APENAS um JSON no formato:
            [
                "kw1",
                "kw2",
                ...
            ]

            Texto a ser analisado:
        """) + f"{
            content
        }"

        inicio = time.perf_counter()
        raw = self.run_prompt(prompt=prompt, timeout=300)
        print(f"Tempo de resposta get_keywords: {time.perf_counter() - inicio:.2f} segundos")
        data = self._fix_json(raw)
        if isinstance(data, list):
            return data

        print("Erro ao analisar JSON para keywords:")
        print(raw)
        raise ValueError(f"JSON inválido: {raw}")

    def score_match(self, keywords: list[str], categories: dict[str, str]) -> dict[str, int]:
        keywords_str = ", ".join(keywords)

        categories_text = "\n".join(
            f"- {cat}: {desc}" for cat, desc in categories.items()
        )

        prompt = textwrap.dedent(f"""
            Você é um avaliador de afinidade. Analise as palavras-chave e atribua uma pontuação de 0 a 10 para cada categoria.

            Regras:
            - 10 = afinidade máxima
            - 5 = moderada
            - 0 = nenhuma

            INSTRUÇÃO FINAL:
            Retorne APENAS um JSON com as chaves iguais às categorias e valores inteiros 0–10.
            Sem explicações.

            PALAVRAS-CHAVE:
            {keywords_str}

            CATEGORIAS:
            {categories_text}
            """)

        raw = self.run_prompt(prompt)

        data = self._fix_json(raw)
        if not isinstance(data, dict):
            raise ValueError(f"JSON inválido recebido: {raw}")

        result = {}
        for key in categories:
            try:
                v = int(data.get(key, 0))
            except:
                v = 0
            result[key] = max(0, min(10, v))
        return result
