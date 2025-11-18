import os
import json
from typing import List, Dict
from google import genai
from google.genai import types

# --- Configuração do Cliente Gemini ---
# O cliente irá buscar a chave automaticamente na variável de ambiente GEMINI_API_KEY
try:
    client = genai.Client()
except Exception as e:
    print("Erro ao inicializar o cliente Gemini. Certifique-se de que a variável de ambiente 'GEMINI_API_KEY' está configurada.")
    print(f"Detalhes: {e}")
    # Você pode descomentar a linha abaixo para configurar a chave diretamente,
    # mas o uso de variáveis de ambiente é a prática recomendada.
    # client = genai.Client(api_key="SUA_CHAVE_AQUI")
    client = None

def fazer_match(keywords: List[str], categories: Dict[str, str]) -> Dict[str, int]:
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
    if client is None:
        print("Impossível executar a função. O cliente Gemini não foi inicializado.")
        return {key: 0 for key in categories.keys()}
    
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
        # Retorna um dicionário com todas as pontuações em 0 em caso de erro
        return {key: 0 for key in category_keys}

# --- Exemplo de Uso ---

# 1. Definição das Categorias (o seu exemplo)
CATEGORIES = {
    "theory_algorithms": "algoritmos, otimização, matemática, lógica, complexidade, física computacional",
    "hardware_embedded_robotics": "circuitos, robótica, prototipação, sistemas embarcados, iot",
    "systems_architecture": "sistemas operacionais, compiladores, arquitetura de computadores, concorrência, baixo nível",
    "networking_distributed": "redes, protocolos, redes sem fio, sistemas distribuídos, iot em escala",
    "platform_infrastructure": "segurança, infraestrutura, nuvem, devops, observabilidade",
    "software_engineering": "linguagens de programação, engenharia de software, testes, qualidade, paradigmas",
    "data_ai": "estatística, machine learning, deep learning, data mining, visão computacional, nlp, engenharia de dados",
    "databases_storage": "modelagem de dados, bancos de dados, sql/no-sql, otimização, big data, armazenamento",
    "applications_services": "aplicativos, produtos digitais, sistemas, empreendedorismo, negócios",
    "design_hci": "design, ux/ui, arte digital, ihc, experiência do usuário",
    "graphics_multimedia": "computação gráfica, animação, renderização, simulação, ar/vr",
    "human_social": "pedagogia, gestão, psicologia, ética, impacto social da tecnologia"
}

# 2. Definição das Palavras-Chave de Teste
KEYWORDS_TEST = ["programação em python", "ensino de programação", "uso de llm", "aprendizado"]

# 3. Execução da Função
print("--- Palavras-Chave de Entrada ---")
print(KEYWORDS_TEST)
print("\n--- Resultado do Match de Afinidade (0-10) ---")

# Chama a função
affinity_scores = fazer_match(KEYWORDS_TEST, CATEGORIES)

# Imprime o resultado formatado
if affinity_scores:
    # Ordena o dicionário por pontuação decrescente para melhor visualização
    sorted_scores = dict(sorted(affinity_scores.items(), key=lambda item: item[1], reverse=True))
    
    # Imprime os resultados formatados
    for category, score in sorted_scores.items():
        print(f"| {category.ljust(30)} | {'⭐' * (score // 2)} ({score}/10)")