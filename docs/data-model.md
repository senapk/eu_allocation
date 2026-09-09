# Modelo de Dados

## Submissões

Submissões importadas ficam em `data/processed/submissions.normalized.json`.

Campos principais:

- `id`: identificador estável da submissão.
- `title`: título.
- `type`: modalidade, como resumo simples ou expandido.
- `status`: estado da submissão.
- `homologated`: indica se deve entrar em alocação quando a política exigir.
- `presented`: indica presença para exportações.
- `track`: trilha.
- `author_name` e `author_email`.
- `advisor_name` e `advisor_email`.
- `session_name`: sessão já existente, quando vier do sistema de origem.

## Revisores

Revisores importados ficam em `data/processed/reviewers.normalized.json`.

Campos principais:

- `id`: email quando disponível; caso contrário, nome normalizado.
- `name`
- `email`
- `type`
- `fields`: áreas declaradas.

## Outputs LLM

Todos os outputs LLM registram metadados:

- `submission_id`
- `provider`
- `model`
- `prompt_version`
- `input_hash`
- `created_at`

Diretórios:

- `data/llm/keywords/`
- `data/llm/category_scores/`
- `data/llm/reviewer_scores/`

Essa separação permite reprocessar uma etapa sem sobrescrever as demais.
