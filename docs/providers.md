# Providers LLM

O provider e o modelo são definidos em `project.json`.

## OpenAI

Configuração padrão:

```json
{
  "llm": {
    "provider": "openai",
    "model": "gpt-4.1-mini",
    "temperature": 0,
    "prompt_version": 1
  }
}
```

Requer:

```bash
export OPENAI_API_KEY="..."
```

## Ollama

Exemplo:

```json
{
  "llm": {
    "provider": "ollama",
    "model": "llama3.1:latest",
    "temperature": 0,
    "prompt_version": 1
  }
}
```

Requer Ollama ativo em `http://localhost:11434`.

## Gemini

Exemplo:

```json
{
  "llm": {
    "provider": "gemini",
    "model": "gemini-2.5-flash",
    "temperature": 0,
    "prompt_version": 1
  }
}
```

Requer:

```bash
export GOOGLE_API_KEY="..."
```

## Dry Run

Para testar sem API:

```bash
uv run eu analyze keywords --project examples/minimal --dry-run
uv run eu score categories --project examples/minimal --dry-run
uv run eu score reviewers --project examples/minimal --dry-run
```

Esse modo não substitui uma categorização real. Ele só valida arquivos, fluxo e outputs.
