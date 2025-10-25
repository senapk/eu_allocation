# Readme

```bash
# Conseguir os arquivos pdf, os dados das submissões e os revisores
# Quando fiz esse script, ainda não tinha exportação no Contest, então foi feito via scraping
# ir na página do contest, acessar o evento, clicar com o botão direito e salvar a página como "submissoes.html"
# Processar o arquivo HTML para extrair as submissões
uv run src/parse_submissoes.py submissoes.html submissoes.csv

# Rodar o scraper para baixar os PDFs das submissões
uv run src/scrap_contest.py submissoes.csv files
```

As estruturas dos csvs é a seguinte:

- revisores.csv: name,type,email,field_1,field_2,field_3,field_4
- submissoes.csv: label,homologado,titulo,tipo,orientador,nome,trilha

Os arquivos originais não estão disponíveis no repositório por conterem dados sensíveis.

```bash
# Extraia o texto dos PDFs para <arquivo>_text.txt
uv run src/pdf2txt.py files/*.pdf

# Configurar sua chave de acesso ao Gemini
export GEMINI_API_KEY="sua_chave_aqui"

# Extraia as palavras-chave e o score dos revisores
uv run src/get_info.py revisores.csv files/*.pdf 

# Coletar todos os dados em um único CSV
uv run src/collect.py keywords.csv cat_scores_.csv rev_scores.csv files/*.json

# Alocar revisores às submissões
uv run src/allocation.py submissions_data.csv rev_scores.csv -o allocation.csv
```
