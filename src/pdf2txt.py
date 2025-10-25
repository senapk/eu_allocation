import argparse
import fitz  # PyMuPDF
import os

def convert_pdf_to_text(pdf_path: str, text_path: str):
    full_text = ""
    
    try:
        documento = fitz.open(pdf_path)
        for page_num in range(documento.page_count):
            page = documento.load_page(page_num)
            text = page.get_text("text")
            full_text += text
        documento.close()
        
        with open(text_path, 'w', encoding='utf-8') as text_file:
            text_file.write(full_text)
        
    except FileNotFoundError:
        print(f"Erro: O arquivo não foi encontrado no caminho: {pdf_path}")
        return None
    except Exception as e:
        print(f"Ocorreu um erro durante o processamento do PDF: {e}")
        return None


def main():
    parser = argparse.ArgumentParser(description="Transforma PDFs em arquivos de texto.")
    parser.add_argument('pdf_files', nargs='+', help='Caminhos para os arquivos PDF a serem processados.')
    parser.add_argument('--force', action='store_true', help='Força a reprocessar arquivos mesmo que o arquivo de texto já exista.')
    args = parser.parse_args()

    for pdf_file in args.pdf_files:
        text_file = pdf_file.replace('.pdf', ".txt")
        
        if not args.force and os.path.exists(text_file):
            print(f"Arquivo de texto já existe para {pdf_file}, pulando...")
            continue

            
        try:
            print(f"Processando {pdf_file}...")
            convert_pdf_to_text(pdf_file, text_file)
            print(f"Texto extraído salvo em: {text_file}")
        except Exception as e:
            print(f"Falha ao processar: {pdf_file}, erro: {e}")



if __name__ == "__main__":
    main()