import csv
from bs4 import BeautifulSoup
from pathlib import Path
import argparse

def parse_submissoes(html_file: str, output_csv: str) -> None:
    """
    Faz o parse de um arquivo HTML de submissões e extrai os dados para CSV.
    
    Args:
        html_file: Caminho para o arquivo HTML de entrada
        output_csv: Caminho para o arquivo CSV de saída
    """
    # Ler o arquivo HTML
    with open(html_file, 'r', encoding='utf-8') as f:
        html_content = f.read()
    
    # Fazer o parse com BeautifulSoup
    soup = BeautifulSoup(html_content, 'html.parser')
    
    # Encontrar todas as linhas da tabela
    rows = soup.find_all('tr')
    
    # Lista para armazenar os dados extraídos
    submissoes: dict[str, dict[str, str]] = {}
    
    for row in rows:
        # Encontrar todas as células da linha
        cells = row.find_all('td')
        
        # Verificar se a linha tem pelo menos 4 células (formato esperado)
        if len(cells) >= 4:
            # Primeira célula contém o link e título
            link_cell = cells[0]
            link_tag = link_cell.find('a')
            
            if link_tag:
                href = link_tag.get('href', '')
                titulo = link_tag.get_text(strip=True)
                nome = cells[1].get_text(strip=True)
                trilha = cells[2].get_text(strip=True)
                last = cells[3].get_text(strip=True)
                tipo = ""
                if last == "":
                    continue
                if last == "Resumo Simples" or last == "Resumo Expandido":
                    tipo = last
                    last = ""
                homologado = False
                if len(cells) == 7:
                    value = cells[6].get_text(strip=True)
                    homologado = "NÃO" not in value
                id = href.replace("/trabalho/", "")
                
                if id not in submissoes:
                    submissoes[id] = {
                        'label': id,
                        'titulo': titulo.lower(),
                        'trilha': trilha.lower(),
                        'nome': nome.lower(),
                        'orientador': last.lower(),
                        'tipo': tipo.lower(),
                        'homologado': "sim" if homologado else "não"
                    }
                else:
                    # Se já existe, apenas atualizar o tipo se necessário
                    if submissoes[id]['tipo'] == "" and tipo != "":
                        submissoes[id]['tipo'] = tipo.lower()
                    if submissoes[id]['orientador'] == "" and last != "":
                        submissoes[id]['orientador'] = last.lower()
                    if submissoes[id]['homologado'] == "não" and homologado:
                        submissoes[id]['homologado'] = "sim"
    
    # Escrever os dados no CSV
    if submissoes:
        with open(output_csv, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, delimiter=',', fieldnames=['label', 'homologado', 'titulo', 'tipo', 'orientador', 'nome', 'trilha'])
            writer.writeheader()
            writer.writerows(submissoes.values())
        
        print(f"✅ Extraídas {len(submissoes)} submissões para {output_csv}")
    else:
        print("❌ Nenhuma submissão encontrada no arquivo HTML")


def main():
    parser = argparse.ArgumentParser(description="Faz o parse de arquivos HTML de submissões e extrai os dados para CSV.")
    parser.add_argument('html_file', type=str, help='Caminho para o arquivo HTML de entrada')
    parser.add_argument('output_csv', type=str, help='Caminho para o arquivo CSV de saída')
    args = parser.parse_args()
    

    parse_submissoes(args.html_file, args.output_csv)


if __name__ == "__main__":
    main()
