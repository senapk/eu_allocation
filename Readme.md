# EU Tools

Ferramenta Python para analisar submissões de eventos, categorizar textos com LLMs, alocar revisores e montar sessões. O projeto nasceu de um fluxo específico do Contest/UFC, mas a organização atual separa código, configuração, dados privados e resultados para permitir reuso por outras organizações.

## Instalação

```bash
uv sync
uv run eu --help
```

Provider padrão de LLM em novos projetos: OpenAI.

Configure a chave conforme o provider escolhido:

```bash
export OPENAI_API_KEY="..."
export GOOGLE_API_KEY="..."
```

Para Ollama, mantenha o serviço local ativo em `localhost:11434` e configure o modelo em `project.json`.

## Estrutura de Projeto

Um projeto operacional é um diretório independente:

```text
project/
  project.json
  config/
    categories.json
    reviewers.json
    reviewer_policy.json
    session_layout.json
  data/
    raw/
      submissions.csv
      reviewers.csv
      pdfs/
    processed/
      texts/
      submissions.normalized.json
      reviewers.normalized.json
    llm/
      keywords/
      category_scores/
      reviewer_scores/
  runs/
```

`data/` e `runs/` são privados por padrão. Versione apenas código, documentação, schemas, configs genéricas e exemplos sintéticos.

## Criar Projeto

```bash
uv run eu init meu-evento
```

Para inicializar este repositório usando o layout histórico (`raw/`, `param/`, `files/`) como fonte:

```bash
uv run eu init . --migrate-current-layout
```

Esse comando copia dados para a estrutura nova sem remover os arquivos antigos.

## Configuração

O arquivo principal é `project.json`:

```json
{
  "project_name": "Example Event",
  "input_format": "contest_csv",
  "llm": {
    "provider": "openai",
    "model": "gpt-4.1-mini",
    "temperature": 0,
    "prompt_version": 1
  },
  "paths": {
    "submissions_csv": "data/raw/submissions.csv",
    "reviewers_csv": "data/raw/reviewers.csv",
    "pdf_dir": "data/raw/pdfs",
    "text_dir": "data/processed/texts",
    "processed_dir": "data/processed",
    "llm_dir": "data/llm",
    "runs_dir": "runs"
  }
}
```

Providers aceitos:

- `openai`
- `ollama`
- `gemini`

Todas as etapas de LLM usam o provider/modelo definidos nesse arquivo. Use `--dry-run` nos comandos de análise/pontuação para testar o fluxo sem chamadas externas.

## Pipeline Recomendado

```bash
uv run eu validate --project meu-evento
uv run eu import submissions --project meu-evento
uv run eu import reviewers --project meu-evento
uv run eu extract text --project meu-evento
uv run eu analyze keywords --project meu-evento
uv run eu score reviewers --project meu-evento
uv run eu score categories --project meu-evento
uv run eu allocate reviewers --project meu-evento
uv run eu allocate sessions --project meu-evento
uv run eu export --project meu-evento --presented
```

Fluxo para testar com exemplo sintético:

```bash
uv run eu import submissions --project examples/minimal
uv run eu import reviewers --project examples/minimal
uv run eu analyze keywords --project examples/minimal --dry-run --force
uv run eu score categories --project examples/minimal --dry-run --force
uv run eu score reviewers --project examples/minimal --dry-run --force
uv run eu allocate reviewers --project examples/minimal
uv run eu allocate sessions --project examples/minimal
uv run eu export --project examples/minimal --presented
```

## Validação

```bash
uv run eu validate --project meu-evento
```

A validação verifica:

- headers obrigatórios dos CSVs;
- submissões sem PDF, texto ou output LLM;
- artefatos sem submissão correspondente;
- revisores duplicados por email ou nome normalizado;
- metadados obrigatórios em outputs LLM;
- categorias desconhecidas nos scores.

## Documentação

- [Quickstart](docs/quickstart.md)
- [Modelo de Dados](docs/data-model.md)
- [Providers LLM](docs/providers.md)
- [Estrutura de Projeto](docs/project-structure.md)
- [Migração do Layout Atual](docs/migration-from-current-project.md)

## Estado do Código Legado

Os scripts históricos em `src/*.py` continuam no repositório para referência e compatibilidade operacional. A interface recomendada para novos usos é a CLI `eu`.
