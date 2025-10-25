import requests
from bs4 import BeautifulSoup
import time # Para adicionar pausas e ser educado com o servidor
import csv
import argparse

parser = argparse.ArgumentParser(description="Script para fazer login e baixar arquivos PDF de um site de concursos.")
parser.add_argument('csv_file', type=str, help='Caminho para o arquivo CSV com os links das submissões')
parser.add_argument('output_dir', type=str, help='Diretório onde os PDFs serão salvos')
args = parser.parse_args()



# --- Suas Credenciais e URLs ---
BASE_URL = "https://contest.quixada.ufc.br" # Substitua pelo domínio real do site
LOGIN_URL = BASE_URL + "/login"
USUARIO = "sena.ufc@gmail.com"  # SEU usuário (email)
SENHA = ""

print("Digite a senha para o usuário", USUARIO)
# Esconder a senha enquanto digita
import getpass
SENHA = getpass.getpass("Senha: ")
# --------------------------------



# 1. Inicia uma sessão para manter os cookies de login
session = requests.Session()

print("Passo 1: Obtendo o token CSRF...")

# 2. Faz um GET na página de login para obter o HTML e o token CSRF
try:
    print(LOGIN_URL)
    response_get = session.get(LOGIN_URL)
    response_get.raise_for_status()  # Levanta erro para códigos de status 4xx/5xx

    # 3. Analisa o HTML para encontrar o valor do token CSRF
    soup = BeautifulSoup(response_get.content, 'html.parser')
    # O token está em um campo hidden com o nome "_csrf"
    csrf_tag = soup.find('input', {'name': '_csrf'})
    
    if csrf_tag and 'value' in csrf_tag.attrs:
        csrf_token = csrf_tag['value']
        print(f"Token CSRF obtido com sucesso: {csrf_token}")
    else:
        print("ERRO: Não foi possível encontrar o token CSRF. O site pode ter mudado.")
        exit()

except requests.exceptions.RequestException as e:
    print(f"Erro ao acessar a página de login: {e}")
    exit()

# 4. Prepara os dados do formulário para o POST
login_data = {
    'username': USUARIO,
    'password': SENHA,
    '_csrf': csrf_token  # Inclui o token dinâmico
}

print("Passo 2: Tentando fazer login...")
# 5. Faz o POST para o endpoint de login
response_post = session.post(LOGIN_URL, data=login_data)

# Verifica se o login foi bem-sucedido
# O site deve redirecionar para uma página interna se o login for OK.
if response_post.status_code == 200 and 'login' not in response_post.url:
    print("✅ Login realizado com sucesso!")
    # O conteúdo da resposta_post agora é a primeira página APÓS o login
    
    # ----------------------------------------------------
    # Passo 3: Continuação (Navegação e Download de PDFs)
    # ----------------------------------------------------
    
    # Exemplo: Acessar uma página restrita (Substitua esta URL)
    pagina_arquivos = BASE_URL + "/evento/14/submissoes#todas"
    print(f"\nPasso 3: Acessando a página de arquivos em: {pagina_arquivos}")
    
    time.sleep(2) # Pausa de 2 segundos para não sobrecarregar o servidor
    
    response_arquivos = session.get(pagina_arquivos)

    if response_arquivos.status_code == 200:
        print("✅ Página de arquivos acessada! O próximo passo é o scraping dos links.")
        
    else:
        print(f"ERRO: Não foi possível acessar a página de arquivos. Código: {response_arquivos.status_code}")
        
else:
    print("❌ Falha no login. Verifique suas credenciais, o BASE_URL ou a estrutura do formulário.")


# abrir arquivo csv com todos os links


with open(args.csv_file, "r", encoding="utf-8") as f:
    reader = csv.DictReader(f)

    errors: dict[str, str] = {}
    for row in reader:
        label = row["label"]
        title = row["titulo"]
        link_pdf = "https://contest.quixada.ufc.br/arquivo/" + label
        print(f"\nPasso 4: Baixando o arquivo PDF de: {link_pdf}")
        response_pdf = session.get(link_pdf)

        # verificar se realmente encontrou um PDF
        if "application/pdf" in response_pdf.headers.get("Content-Type", ""):
            with open(args.output_dir + "/" + label + ".pdf", "wb") as f:
                f.write(response_pdf.content)
            print(f"✅ Download do PDF {label} concluído com sucesso!")
        else:
            print(f"ERRO: O conteúdo baixado não é um PDF. Código: {response_pdf.status_code}")
            errors[label] = title
        
    if errors:
        print("\nArquivos que não foram baixados corretamente:")
        for label, title in errors.items():
            print(f"- {label}: {title}")    
