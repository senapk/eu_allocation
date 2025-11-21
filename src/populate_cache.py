import argparse
import json
import os

def main():
    parser = argparse.ArgumentParser(description="Classificador de afinidade usando Gemini API")
    parser.add_argument("--info", "-i", type=str, required=True, help="Json de referencia com os revisores ou das categorias")
    parser.add_argument("--files", "-f", nargs='+', type=str, help="lista de arquivos a serem categorizados")
    parser.add_argument("--print", "-p", action='store_true', help="Imprimir resultados")
    args = parser.parse_args()



main()