import json
from google import genai
from google.genai import types

# --- Configuração do Cliente Gemini ---
# O cliente irá buscar a chave automaticamente na variável de ambiente GEMINI_API_KEY


def fazer_match(keywords: list[str], categories: dict[str, str]) -> dict[str, int] | None:
    """
    Usa a API do Gemini para pontuar (de 0 a 10) o quanto uma lista de palavras-chave 
    se enquadra em cada categoria fornecida.

    Args:
        keywords: Uma lista de palavras-chave a serem analisadas.
        categories: Um dicionário onde a chave é o nome da categoria e o valor é 
                    a descrição textual dos temas da categoria.

    Returns:
        Um dicionário com o nome da categoria como chave e a pontuação (0-10) como valor.
    """
    try:
        client = genai.Client()
    except Exception as e:
        print("Erro ao inicializar o cliente Gemini. Certifique-se de que a variável de ambiente 'GEMINI_API_KEY' está configurada.")
        print(f"Detalhes: {e}")
        print("Impossível executar a função. O cliente Gemini não foi inicializado.")
        return None
    
    # 1. Preparar o Conteúdo do Prompt
    keywords_str = ", ".join(keywords)
    
    category_descriptions = ""
    for category, description in categories.items():
        category_descriptions += f"- **{category}**: {description}\n"

    prompt = f"""
    Você é um sistema de avaliação de afinidade. Sua tarefa é analisar o conjunto de palavras-chave
    fornecido e pontuar o quanto elas se encaixam em cada uma das categorias listadas.

    **Pontuação**: Use uma escala de 0 a 10.
    - **10**: Afinidade máxima (As palavras-chave descrevem perfeitamente o tema da categoria).
    - **5**: Afinidade moderada (As palavras-chave têm alguma relação, mas não são o foco principal).
    - **0**: Nenhuma afinidade (As palavras-chave são irrelevantes para a categoria).

    ---
    **PALAVRAS-CHAVE A SEREM ANALISADAS:**
    {keywords_str}
    ---
    **CATEGORIAS E SUAS DESCRIÇÕES:**
    {category_descriptions}
    ---
    **INSTRUÇÃO FINAL**: Analise as palavras-chave *em conjunto* com as descrições das categorias e
    retorne estritamente um objeto JSON com as chaves sendo os nomes exatos das categorias (por exemplo: 'theory_algorithms') 
    e os valores sendo a pontuação INTEIRA de 0 a 10. NÃO inclua nenhum texto adicional além do JSON.
    """
    
    # 2. Definir o Esquema de Resposta Estruturada
    # Isso garante que o modelo retorne exatamente o dicionário esperado.
    category_keys = list(categories.keys())
    
    # Cria a propriedade JSON para cada categoria (esperando um inteiro de 0 a 10)
    json_properties = {
        key: types.Schema(type=types.Type.INTEGER, description=f"Pontuação de 0 a 10 para a afinidade com a categoria {key}.", minimum=0, maximum=10)
        for key in category_keys
    }

    schema = types.Schema(
        type=types.Type.OBJECT,
        properties=json_properties,
        required=category_keys
    )
    
    # 3. Chamar a API do Gemini
    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash', # Modelo rápido e ideal para tarefas de classificação/pontuação
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=schema,
            ),
        )
        
        # O resultado vem como uma string JSON que precisa ser parseada
        # Para modelos que usam 'response_mime_type="application/json"', 
        # o 'response.text' contém o JSON limpo.
        return json.loads(response.text)

    except Exception as e:
        print(f"Ocorreu um erro durante a chamada da API do Gemini: {e}")
        # check if overloaded and give a 5 seconds sleep before returning
        if "503" in str(e):
            import time
            print("Rate limit exceeded. Aguardando 5 segundos antes de continuar...")
            time.sleep(5)
        # Retorna um dicionário com todas as pontuações em 0 em caso de erro
        return None