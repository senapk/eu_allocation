# Quickstart

Este guia roda o pipeline com dados sintéticos e sem chamadas externas de LLM.

## 1. Verificar CLI

```bash
uv sync
uv run eu --help
```

## 2. Importar dados sintéticos

```bash
uv run eu import submissions --project examples/minimal
uv run eu import reviewers --project examples/minimal
```

## 3. Executar análise sem API

```bash
uv run eu analyze keywords --project examples/minimal --dry-run --force
uv run eu score categories --project examples/minimal --dry-run --force
uv run eu score reviewers --project examples/minimal --dry-run --force
```

`--dry-run` usa um provider determinístico simples. Ele serve para validar o fluxo, não para produzir classificação final.

## 4. Gerar alocações e exportações

```bash
uv run eu allocate reviewers --project examples/minimal
uv run eu allocate sessions --project examples/minimal
uv run eu export --project examples/minimal --presented
```

Os resultados ficam em `examples/minimal/runs/<timestamp>/exports/`.

## 5. Usar em um evento real

```bash
uv run eu init meu-evento
```

Depois coloque:

- submissões em `meu-evento/data/raw/submissions.csv`;
- revisores em `meu-evento/data/raw/reviewers.csv`;
- PDFs em `meu-evento/data/raw/pdfs/`;
- categorias em `meu-evento/config/categories.json`;
- regras de sessão em `meu-evento/config/session_layout.json`.

Em seguida rode o pipeline descrito no README.
