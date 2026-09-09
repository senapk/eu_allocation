# Migração do Layout Atual

O layout histórico usa:

- `raw/`
- `param/`
- `files/`
- `output/`

O layout reutilizável usa:

- `config/`
- `data/raw/`
- `data/processed/`
- `data/llm/`
- `runs/`

Para criar a estrutura nova no repositório atual e copiar artefatos existentes:

```bash
uv run eu init . --migrate-current-layout
```

O comando copia:

- `raw/submissions.csv` para `data/raw/submissions.csv`;
- `raw/revisors.csv` para `data/raw/reviewers.csv`;
- `param/categories.json` para `config/categories.json`;
- `param/revisors.json` para `config/reviewers.json`;
- `files/*.pdf` para `data/raw/pdfs/`;
- `files/*.txt` para `data/processed/texts/`;
- `files/*.json` para `data/llm/`.

Arquivos antigos não são removidos.

Depois da migração:

```bash
uv run eu validate --project .
uv run eu import submissions --project .
uv run eu import reviewers --project .
```

Somente após validar o fluxo novo faz sentido decidir se os scripts antigos devem virar wrappers ou ser removidos.
