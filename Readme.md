# Readme

## scripts

- `submission.py`: carrega o arquivo csv de submissões exportado pelo Contest


## Como usar este repositório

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

Os arquivos originais não estão disponíveis no repositório por conterem dados sensíveis.

```bash
# Extraia o texto dos PDFs para <arquivo>_text.txt
uv run src/pdf2txt.py files/*.pdf

# Configurar sua chave de acesso ao Gemini
export GEMINI_API_KEY="sua_chave_aqui"

# Extraia as palavras-chave e o score dos revisores. Vai demorar um pouco dependendo do número de PDFs e Revisores.
# Você pode parar e retomar esse processo a qualquer momento, ele não vai repetir o que já foi feito.
# Se você inserir novos PDFs, ele vai processar apenas os novos.
uv run src/get_info.py revisores.csv files/*.pdf 

# pegar as keywords, use a versão para controlar a persistencia. Se a execução for interrompida, pode retomar sem perder o que já foi feito.
# se precisar mudar algo no prompt ou nos trabalhos, você pode aumentar a versão para forçar a reextração
uv run src/get_keywords.py --files files/2299.txt --version 2
# Pontue o trabalho em relação às categorias e em relação aos revisores
# use o categorize (internamente escolha entre o gpt, gemini, ollama, etc) para pontuar
uv run src/categorize.py --cat --info param/categories.json --version 1 --files files/*.json
uv run src/categorize.py --rev --info param/reviewers.json --version 1 --files files/*.json

# analise as categorias das submissões
uv run src/sessions.py --sub raw/submissions.csv --cat param/categories.json --files files/*.json --eval

# tentar alocar as sessões
uv run src/sessions.py --sub raw/submissions.csv --cat param/categories.json --files files/*.json --allocate

# Coletar todos os dados em um único CSV
uv run src/collect.py keywords.csv cat_scores.csv rev_scores.csv files/*.json

# Alocar revisores às submissões
uv run src/allocation.py submissoes.csv rev_scores.csv -o allocation.csv
```

## Resultados de Score de Revisão

```txt
'minha feira: uma proposta de solução para modernização das feiras d...' | Bruno Góis M...: 10; Francisco Vi...: 10; 
'minicurso narrativas de dados com ia                                  ' | Régis Pires ...: 10; Lívia Almada...: 10; 
'monitoria de desenvolvimento de software para web e desenvolvimento...' | Matheus Lean...: 10; Bruno Góis M...: 10; 
'monitoria em desenvolvimento de software para web e para dispositiv...' | Emanuel Ferr...: 10; Lana Beatriz...: 10; 
'monitorias: experiências vivenciadas como monitora de matemática bá...' | Thiago Alves...:  9; Paulo Henriq...:  9; 
'núcleo de práticas lúdico-esportivas e a importância do projeto na ...' | Valdemir Per...: 10; Victória de ...:  9; 
'número de 2-queima para grafos leque                                  ' | Fabio Carlos...: 10; Atílio Gomes...: 10; 
'o design punitivo e recompensador de dark souls                       ' | Rainara Maia...:  9; Paulo Victor...:  9; 
'o esporte como aliado no equilíbrio emocional dos alunos no context...' | Lívia Almada...:  9; Matheus Lean...:  9; 
'o processo de criação da marca desenroladas: design como ferramenta...' | Tarcísio Bez...: 10; Rainara Maia...:  9; 
'o uso do modelo de arquitetura c4 para documentação de software ful...' | Jefferson de...: 10; Sidartha Aze...: 10; 
'olha pro céu meu amor: entre linhas luas e encontros                  ' | Ryanne de Ol...:  9; Valdemir Per...: 10; 
'oficina de nuvens em aquarela                                         ' | Paulo Victor...:  9; Tarcísio Bez...: 10; 
'organização da jornada literária - um aplicativo para o acompanhame...' | Carla Ilane ...: 10; Emanuel Ferr...: 10; 
'otimização da preparação para o enem com inteligência artificial: u...' | Carlos Igor ...:  9; Régis Pires ...: 10; 
'patrimônio e tecnologia: a construção de um acervo digital para mus...' | Brena Rodrig...:  9; Jefferson de...: 10; 
'pequenos e distópicos passos narrativos: relato sobre atividade de ...' | Israely Lima...: 10; Talita Vasco...: 10; 
'pesquisa de boas práticas de realidade aumentada e hsl em museus      ' | João Vilnei ...: 10; Rubens Ferna...: 10; 
'plataforma studai: ferramenta gamificada de apoio à preparação para...' | Antonia Dian...: 10; Brena Rodrig...: 10; 
'plataforma virtual de suporte para alfabetizadores: proposta e aval...' | Jânio Cayo B...:  9; Carla Ilane ...: 10; 
'primeiro ano de atividades do projeto pibic “museus aumentados”       ' | Lana Beatriz...: 10; Thalita Mari...: 10; 
'produtor+: elicitação de requisitos para um sistema de conexão entr...' | Mateus Gonça...: 10; Lucas Moura ...: 10; 
'projeto de apadrinhamento de calouros em engenharia de software       ' | enyo jose tavares goncalves :  9; Antonia Dian...:  9; 
'projeto de arquitetura para efeitos digitais de áudio utilizando fpga ' | Thiago Werll...: 10; Cristiano Ba...: 10; 
'projeto de iniciação a docência - matemática básica e discreta        ' | Samy Soares ...: 10; Taís Rodrigu...:  9; 
'planta check: uso da tecnologia para desenvolvimento e apoio à agri...' | Wellington d...: 10; José Fernand...: 10; 
'ponto eletrônico para a casa do ancião de quixeramobim                ' | Francisco Ál...: 10; Israely Lima...: 10; 
'projeto de crochê                                                     ' | José Ronildo...:  9; João Vilnei ...:  9; 
'qufc - um ambiente de aprendizado colaborativo                        ' | Thalita Mari...: 10; Bruno Góis M...: 10; 
'qufc - um ambiente de aprendizado colaborativo                        ' | Matheus Lean...: 10; enyo jose tavares goncalves : 10; 
'relato de experiência de monitoria na disciplina de gerência de red...' | Antonio Rafa...: 10; Maria Isador...:  9; 
'relato de experiência durante o projeto olha pro céu meu amor – opcma ' | Paulo Victor...: 10; Francisco Ál...:  9; 
'relato de experiência na monitoria de técnicas de programação para ...' | Francisco He...: 10; Michel Sales...:  9; 
'relato de experiência programa de acolhimento e incentivo à permanê...' | Emanuella Be...:  9; Tarcísio Bez...: 10; 
'relato de experiência: auxiliando a adaptação do ensino para profes...' | Marcelo Mart...: 10; leonara de medeiros braz   : 10; 
'relato de experiência: criação de identidade visual e manual de mar...' | Wesley Castr...: 10; Gerlyson Gir...:  9; 
'relato de experiência: célula de comunicação e eventos                ' | Brenno Buarq...: 10; Wesley Castr...: 10; 
'relato de experiência: monitoria em práticas e técnicas de redes de...' | Maria Isador...: 10; Antonio Rafa...: 10; 
'relato de experiência: oficina gridverso: explorando o universo da ...' | Taís Rodrigu...:  9; Victória de ...: 10; 
'relato de monitoria de matemática básica e discreta                   ' | Roberto Cabr...:  9; Paulo de Tar...: 10; 
```

## Resultado de Carga por Revisor

```txt
Carga final: 12 | Resumos Expandidos: 3 | Resumos Simples: 3 | Revisor: Michel Sales Bonfim
Carga final: 10 | Resumos Expandidos: 2 | Resumos Simples: 4 | Revisor: Paulo Armando Cavalcante Aguilar
Carga final: 11 | Resumos Expandidos: 3 | Resumos Simples: 2 | Revisor: Paulo Henrique Macêdo de Araújo
Carga final: 12 | Resumos Expandidos: 3 | Resumos Simples: 3 | Revisor: Paulo Victor Barbosa de Sousa
Carga final: 12 | Resumos Expandidos: 2 | Resumos Simples: 6 | Revisor: Paulo de Tarso Guerra Oliveira
Carga final: 13 | Resumos Expandidos: 4 | Resumos Simples: 1 | Revisor: Paulyne Matthews Jucá 
Carga final: 12 | Resumos Expandidos: 3 | Resumos Simples: 3 | Revisor: Rainara Maia Carvalho
Carga final: 11 | Resumos Expandidos: 3 | Resumos Simples: 2 | Revisor: Rayane Kelly de Sousa Freitas
Carga final: 11 | Resumos Expandidos: 3 | Resumos Simples: 2 | Revisor: Robert Vinícius Oliveira Gonçalves
Carga final: 11 | Resumos Expandidos: 3 | Resumos Simples: 2 | Revisor: Roberto Cabral Rabêlo Filho
Carga final: 12 | Resumos Expandidos: 4 | Resumos Simples: 0 | Revisor: Rubens Fernandes Nunes
Carga final: 11 | Resumos Expandidos: 2 | Resumos Simples: 5 | Revisor: Ryanne de Oliveira Paz
Carga final: 13 | Resumos Expandidos: 4 | Resumos Simples: 1 | Revisor: Régis Pires Magalhães
Carga final: 11 | Resumos Expandidos: 3 | Resumos Simples: 2 | Revisor: Samy Soares Passos de Sá
Carga final: 12 | Resumos Expandidos: 4 | Resumos Simples: 0 | Revisor: Sidartha Azevedo Lobo de Carvalho
Carga final: 13 | Resumos Expandidos: 4 | Resumos Simples: 1 | Revisor: Talita Vasconcelos da Silva
Carga final: 11 | Resumos Expandidos: 2 | Resumos Simples: 5 | Revisor: Tarcísio Bezerra Martins Filho
Carga final: 11 | Resumos Expandidos: 3 | Resumos Simples: 2 | Revisor: Taís Rodrigues Sandes 
Carga final: 12 | Resumos Expandidos: 3 | Resumos Simples: 3 | Revisor: Thalita Maria Firmino de Moura
Carga final: 13 | Resumos Expandidos: 4 | Resumos Simples: 1 | Revisor: Thiago Alves Gomes de Sousa 
Carga final: 12 | Resumos Expandidos: 4 | Resumos Simples: 0 | Revisor: Thiago Werlley Bandeira da Silva
Carga final: 11 | Resumos Expandidos: 2 | Resumos Simples: 5 | Revisor: Valdemir Pereira de Queiroz Neto
Carga final: 13 | Resumos Expandidos: 2 | Resumos Simples: 7 | Revisor: Victória de Oliveira Lima
Carga final: 11 | Resumos Expandidos: 3 | Resumos Simples: 2 | Revisor: Vitor Reiel Moura de Lima
Carga final: 13 | Resumos Expandidos: 4 | Resumos Simples: 1 | Revisor: Wagner Guimarães Al-Alam
Carga final: 12 | Resumos Expandidos: 3 | Resumos Simples: 3 | Revisor: Wellington de Sousa Umbelino
Carga final: 11 | Resumos Expandidos: 2 | Resumos Simples: 5 | Revisor: Wesley Castro Sabino
```
