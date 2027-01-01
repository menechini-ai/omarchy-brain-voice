---
name: idea-brain
description: >-
  Use when registrar ou avaliar uma ideia no cofre (ideas/) com o modelo _templates/idea.md. Not for study-brain, project-brain ou artigo.
metadata:
  author: omarchy-brain-voice
  tags: [second-brain, idea]
---

# Ideia no cofre

## Purpose

Registrar e avaliar uma ideia no cofre em `ideas/<slug>.md`, com custo, esforço e o menor teste possível, sem duplicar ideias existentes.

## Usage

Use este fluxo para cada ideia:

1. Call `memory_query` em `ideas/` antes de criar.
2. Run `memory_write_page` com o modelo `_templates/idea.md`.
3. Validate o cabeçalho e a linha em `ideas/00-how-to-save-ideas.md`.
4. Atualize o status só depois de confirmação do dono do cofre.

## Passo a passo

1. **Antes de criar, busque** (`memory_query` em `ideas/`): se já existe ideia parecida, mostre-a e proponha atualizar em vez de duplicar.
   **Anotar.** `memory_write_page` (workspace `default`, projeto `secondbrain`) em `ideas/<ideia-em-kebab>.md`
   com o modelo `_templates/idea.md`, `status: nova`. Preencha problema, como poderia funcionar, custo e esforço
   (baixo, médio ou alto, e por quê) e o **menor teste possível** como próximo passo.
2. **"Vê se já existe".** Pesquise na internet (no máximo 3 buscas e 3 páginas), preencha "O que já existe" em
   2 a 4 pontos e liste as fontes com link e data.
3. **Ligar.** `memory_query` para achar notas relacionadas e linkar em "Relação com o que já existe".
   **Indexar (sempre que criar uma ideia nova).** Acrescente UMA linha em `ideas/00-how-to-save-ideas.md`, na seção "Ideias registradas": `- [[ideas/<ideia>]]: <resumo em uma linha> (status: nova).` Use `memory_patch_page` com `append` no fim da página (leia a página antes para pegar o `expected_page_id`). É o que impede a ideia de ficar órfã no grafo. Ideia já indexada não ganha linha repetida.
4. **Status:** `nova` → `avaliando` → `virou-tarefa` (linha em `tasks/list.md`) ou `virou-projeto`
   (pasta `projects/<project>/`, ver skill `project-brain`) ou `descartada`. Descartar só com confirmação; nunca apagar a nota.
   Mudou o status: troque também o "(status: ...)" da linha da ideia no índice (`memory_patch_page` na seção "Ideias registradas").
5. **Nota curta:** "Resumo curto" de 2 a 3 linhas, esforço e o menor teste; no máximo ~20 linhas.
6. **Responda curto:** uma frase com a ideia e o próximo passo.

Sem senha, chave ou token. Atualize com `memory_patch_page`, nunca recrie por cima.

## Fontes oficiais

Pesquise em sites oficiais (documentação e site do projeto ou fornecedor, GitHub oficial, RFC, blog oficial) usando a pesquisa própria do agente (WebSearch e WebFetch); nunca abra janela de navegador nem chame web_search/close_search. Prefira o oficial para detalhes, versões e números; o resultado da busca serve para a visão geral e para escolher onde aprofundar. Fato que só uma página não oficial sustenta fica com [?]. Blog, fórum ou vídeo só como complemento, marcado "não oficial".

## Nome de arquivo (regra fixa)
Nomes de arquivo e pasta no cofre SEMPRE em inglês, em kebab-case, minúsculas, sem acento (ex.: `observability.md`, `cilium-policies.md`, `study/cilium/`). O conteúdo continua em português; o `title` e os `aliases` podem ter o nome em português. O nome é único no cofre (o Obsidian acha `[[link]]` pelo nome do arquivo), então arquivo de uma tecnologia grande leva o prefixo dela (`cilium-networking.md`).

## Checklist antes de dizer "pronto"

Confira a nota gravada (ideia); se faltar algo, corrija com `memory_patch_page` antes de responder:
- Cabeçalho completo conforme o modelo em `_templates/`: `title`, `id` (só em estudo, artigo e fonte; único: `memory_query` pelo id), `created` e `updated` (data de hoje; ao mudar uma nota existente, atualize `updated`), `abstract` e `tags` com pelo menos 1 item.
- `abstract` e "Resumo curto" preenchidos; esforço e menor teste escritos.
- A ideia tem a sua linha em "Ideias registradas" de `ideas/00-how-to-save-ideas.md` (sem ela, o `brain_graph.py graph` a lista como "sem link de entrada").
- Pelo menos 1 link `[[nota]]` para uma nota que existe (é o que liga a nota no grafo do Obsidian). Sem parente óbvio, linke o mapa (`study/00-study-map`) ou o estudo de origem.
- Nenhum campo do modelo ficou com `<...>` sem preencher.
- Leia de volta a nota gravada e a linha do índice; retorno de ferramenta não prova o conteúdo. Se uma edição falhar no meio, preserve o que já foi gravado e corrija só o que falta.
Diga em uma frase o que foi corrigido, se algo foi.
- Links no formato com caminho (`[[study/cilium/cilium]]`) e, depois de gravar, `python3 -I ~/.claude/skills/maintenance-brain/scripts/brain_graph.py header` (cabeçalho duplo e aspas).

## Examples

Exemplo de pedido: anota a ideia de usar OPA para validar manifests. Resultado esperado: nota curta em `ideas/opa-manifest-validation.md`, linha nova no índice e próximo passo com o menor teste possível.

```
Pedido: tenho uma ideia de cache local para o índice do cofre.
Saída curta: ideia registrada em ideas/local-index-cache.md; esforço médio; próximo passo: medir o tamanho do índice.
```

## Prerequisites

- Cofre local configurado com `_templates/idea.md` e o índice `ideas/00-how-to-save-ideas.md`.
- Acesso ao ai-memory (`memory_query`, `memory_write_page`, `memory_patch_page`).
- Pesquisa na internet só em sites oficiais, quando o pedido for "vê se já existe".

## Limitations

- Não cria a nota se já existir uma ideia parecida: atualiza a existente.
- Não descarta ideia nem muda o status para `virou-projeto` sem confirmação do dono do cofre.
- Não busca em blogs, fóruns ou vídeos como fonte principal; complemento não oficial fica marcado `[?]`.
- Nota curta, com no máximo ~20 linhas; não guarda segredo nem transcrição.

## Troubleshooting

- **Error: modelo `_templates/idea.md` ausente.** Causa: kit ou cofre incompleto. Solução: reinstale os modelos do kit e confirme a pasta `_templates/`.
- **Error: linha de índice duplicada.** Causa: a ideia já foi indexada antes. Solução: edite a linha existente com `memory_patch_page`, sem acrescentar outra.
- **Error: `memory_query` vazio para uma ideia já citada.** Causa: nome fora do padrão kebab-case. Solução: valide o nome em inglês e grave no caminho `ideas/<slug>.md`.
