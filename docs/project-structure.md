# Estrutura de Projeto

Um projeto operacional deve ficar separado do código da ferramenta quando houver dados reais.

```text
project/
  project.json
  config/
  data/
  runs/
```

## `project.json`

Fonte principal de configuração. Define formato de entrada, provider/modelo LLM e paths.

## `config/`

Contém decisões humanas:

- `categories.json`: taxonomia usada para pontuação.
- `reviewers.json`: descrições dos revisores para pontuação.
- `reviewer_policy.json`: número de revisores, carga e filtros.
- `session_layout.json`: salas, blocos, capacidades e grupos de categorias.

## `data/raw/`

Dados originais recebidos da organização ou sistema externo. Deve ser privado por padrão.

## `data/processed/`

Dados normalizados e derivados deterministicamente, como textos extraídos e JSONs normalizados.

## `data/llm/`

Resultados probabilísticos dos modelos. Cada arquivo deve ter metadados suficientes para auditoria.

## `runs/`

Resultados finais por execução. Cada execução cria um diretório com `manifest.json`, exports e métricas.
