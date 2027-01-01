---
name: study-brain
description: >-
  Use when estudar uma fonte ou conceito e gravar nota em study/ com os modelos _templates/study.md, source.md ou study-plan.md. Not for idea-brain ou article-brain.
metadata:
  author: omarchy-brain-voice
  tags: [second-brain, study]
---

# Estudo no cofre

O cofre não é depósito de transcrições: guarda a conclusão e o ponteiro, nunca o texto bruto.

## Purpose

Transformar uma fonte ou um conceito em nota de estudo durável em `study/`, nos modelos de `_templates/`, com fontes oficiais e incertezas marcadas.

## Usage

Use o estudo para consolidar um conceito por arquivo:

1. Call `memory_query` em `study/` antes de criar qualquer nota.
2. Run WebFetch/WebSearch em fontes oficiais e leia a fonte inteira em blocos.
3. Validate o modelo `_templates/study.md`, as fontes e os links `[[nota]]`.
4. Grave com `memory_write_page` ou atualize com `memory_patch_page` e responda curto.

## Onde cada coisa mora
- `study/<area>/<conceito>.md`: conceito, modelo `_templates/study.md` (longa e aprofundada: 120 a 300 linhas, com resumo curto no topo).
- `study/sources/<slug>.md`: uma nota por fonte lida, modelo `_templates/source.md` (até ~40 linhas).
- `study/queue/<slug>.md`: plano de estudo ainda não feito, modelo `_templates/study-plan.md`.
- Aula (`lessons/`): modelo `_templates/lesson.md`, gravada pelo modo professora da voz; esta skill não escreve aula, mas a aula usa o estudo como base e só anota dúvidas.
- `study/00-study-map.md`: trilhas, nível e fila.
- Gravar sempre com `memory_write_page` (workspace `default`, projeto `secondbrain`); atualizar com `memory_patch_page`.

## Pastas de `study/` (uma por área)
Cada conceito vai na pasta da sua área: `cilium/`, `spire/`, `argo-cd/` (tecnologia com notas próprias), `kubernetes/`, `networking/`, `observability/`, `security/` (áreas). Antes de gravar, veja qual pasta serve (`ls` ou `memory_query`); crie pasta nova só para uma tecnologia ou área nova, com nome em inglês. `00-*.md` (guias e mapa) e `articles/` ficam na raiz de `study/`. O link `[[nome]]` continua pelo nome do arquivo, então mover de pasta não quebra nada.

## Regras de conteúdo (fixas)
1. **Um conceito por arquivo.** Cada nota em `study/` trata de UM conceito, com o nome dele (`cilium.md`, `envoy-proxy.md`, `opa-gatekeeper.md`). Pedido com vários assuntos ("cilium, envoy e opa") vira um arquivo para cada, estudados e gravados separadamente. Nunca uma nota com vários conceitos no nome (nada de `cilium-envoy-opa.md`).
   Exceção aprovada pelo dono do cofre: conceitos que formam uma unidade e não fazem sentido separados podem ficar juntos num arquivo só (hoje: `spiffe-spire`, `opa-gatekeeper`, `golden-signals-sre`). Ferramentas independentes entre si (Cilium, Envoy, OPA...) nunca se juntam.
2. **Nada repetido.** Antes de escrever cada conceito, `memory_query`. Se já existe, atualize esse arquivo; não crie outro. Um fato mora em um arquivo só; quando um conceito precisa de outro, escreva só o `[[link]]` (e a seção "Conceitos ligados"), nunca copie o texto.
3. **Pergunta ou informação nova sobre um assunto já estudado** entra DENTRO do arquivo que já existe (`memory_patch_page`, na seção certa, ou em "Dúvidas e o que conferir"), com a fonte nova em `fontes` e `updated` com a data de hoje. Não cria nota nova nem arquivo de "complemento".
4. **Pedido que mistura assuntos** é separado antes de gravar: diga em uma linha quais arquivos vai criar e quais já existem e serão atualizados.
5. **Contradição entre fontes.** Quando uma fonte nova discorda do que a nota já diz, não troque o texto em silêncio: o histórico do que se acreditava e por quê é o que a nota tem de melhor que uma busca. Com `memory_patch_page`, escreva as DUAS posições, cada uma com a fonte e a data ("a fonte X, de <data>, diz...; a fonte Y, de <data>, diz..."). Marque a antiga como "superada" só se a nova for claramente melhor evidência (oficial e mais recente); caso contrário deixe as duas e a dúvida em "Dúvidas e o que conferir" com `[?]`. Mantenha as duas em `fontes`, atualize `updated` (e `confidence`, se mudar). Nunca invente um fato para fechar a dúvida. Na resposta, diga "Contradição: nenhuma" ou o que mudou.

## Entrevista antes de estudar (grill-me)

Método de Matt Pocock (github.com/mattpocock/skills, skill `grilling`). Se o pedido for vago ou amplo, entreviste antes de pesquisar: monte uma árvore de decisões (objetivo, o que já sabe, profundidade, onde vai aplicar). Em texto, pergunte em rodadas numeradas, cada pergunta com a sua resposta recomendada, escrita para que "sim" aceite. Em voz, uma pergunta por vez. Fato que dá para achar (cofre, memory_query) você mesmo busca; só decisão vai para o usuário. Termine quando não sobrar ramo aberto e o combinado estiver dito em uma frase. Pedido já específico, ou "direto": pule.

## O loop
1. **Entenda o pedido.** Link ou arquivo = fonte. Só um tema = conceito. "Estudar X depois" = plano.
2. **Leia de verdade** (WebFetch/WebSearch ou o arquivo). Texto longo, em blocos; não resuma pelo título.
   Se não conseguir ler, diga o que falhou: não invente conteúdo.
3. **Objetivo.** Se não estiver claro ("para aplicar", "para entrevista"), pergunte uma vez; se já está, não.
4. **Antes de criar, busque** (`memory_query`): se a nota existe, atualize em vez de duplicar.
5. **Preencha o modelo inteiro**, em português simples para iniciante; cada termo técnico explicado uma vez.
6. **Fontes:** título, link e data de acesso. Dois pontos de vista independentes quando for conceito da internet.
7. **Responda curto:** 2 a 4 frases com a ideia central e o que muda na prática; ofereça aprofundar ou revisar.

## Quando vira nota
Merece: modelo mental novo, número que muda decisão, prática aplicável, correção de algo que eu acreditava.
Não merece: repetição, notícia sem consequência, opinião sem evidência: diga "isso já está em <nota>".

## Revisão ("o que eu já estudei sobre X")
`memory_query` em `study/`, leia só as notas relevantes e responda: o que está consolidado, o que está em
aberto (seção "Dúvidas e o que conferir") e qual seria a próxima fonte.

## Regras
- Nunca guardar transcrição, PDF ou vídeo. Não inventar autor, data ou número.
- Incerteza marcada com `[?]`; sem fonte, dizer que a nota é explicação do agente.
- Uma nota por fonte; fonte relida atualiza a mesma nota.
- Sem senha, chave ou token. Nunca apagar sem pedir.

## Fontes oficiais

Pesquise em sites oficiais (documentação e site do projeto ou fornecedor, GitHub oficial, RFC, blog oficial) usando a pesquisa própria do agente (WebSearch e WebFetch); nunca abra janela de navegador nem chame web_search/close_search. Prefira o oficial para detalhes, versões e números; o resultado da busca serve para a visão geral e para escolher onde aprofundar. Fato que só uma página não oficial sustenta fica com [?]. Blog, fórum ou vídeo só como complemento, marcado "não oficial".

## Nome de arquivo (regra fixa)
Nomes de arquivo e pasta no cofre SEMPRE em inglês, em kebab-case, minúsculas, sem acento (ex.: `observability.md`, `cilium-policies.md`, `study/cilium/`). O conteúdo continua em português; o `title` e os `aliases` podem ter o nome em português. O nome é único no cofre (o Obsidian acha `[[link]]` pelo nome do arquivo), então arquivo de uma tecnologia grande leva o prefixo dela (`cilium-networking.md`).

## Checklist antes de dizer "pronto"

Confira a nota gravada (estudo, fonte ou plano); se faltar algo, corrija com `memory_patch_page` antes de responder:
- Cabeçalho completo conforme o modelo em `_templates/`: `title`, `id` (só em estudo, artigo e fonte; único: `memory_query` pelo id), `created` e `updated` (data de hoje; ao mudar uma nota existente, atualize `updated`), `abstract` e `tags` com pelo menos 1 item.
- `confidence`: `high` só se os fatos foram conferidos em site oficial; senão `medium` ou `low`.
- `fontes` com título, link e data de acesso (nada de "docs" solto).
- Pelo menos 1 link `[[nota]]` para uma nota que existe (é o que liga a nota no grafo do Obsidian). Sem parente óbvio, linke o mapa (`study/00-study-map`) ou o estudo de origem.
- Nenhum campo do modelo ficou com `<...>` sem preencher.
- Leia de volta o arquivo gravado (cabeçalho e trechos mudados); retorno de ferramenta não prova o conteúdo. Se uma edição falhar no meio, preserve o que já foi gravado e corrija só o que falta.
Diga em uma frase o que foi corrigido, se algo foi.

## Origem de cada afirmação (conceito do grafo de conhecimento)
- Cada bloco de comando ou YAML leva logo abaixo uma linha: `> Fonte: <página oficial>` (copiado) ou `> Montado por mim, não testado`. Comando sem origem não entra.
- Links no formato com caminho: `[[study/cilium/cilium]]` (o ai-memory reescreve para esse formato). Nome de nota único no cofre: plano de fila e estudo não podem ter o mesmo nome.
- Depois de gravar: `python3 -I ~/.claude/skills/maintenance-brain/scripts/brain_graph.py header` (cabeçalho duplo, aspas, `<...>`) e `graph` (links sem destino, nomes repetidos). O cabeçalho duplo do ai-memory se junta com a skill `review-brain`.
- Sintaxe Obsidian (skill `obsidian-markdown`): wikilink em propriedade do cabeçalho sempre entre aspas; o link resolve pelo nome do arquivo e não pelo alias (`[[nota|alias]]`); em tabela escreva `[[nota\|alias]]`; aviso de "não testado" pode ser callout `> [!warning]`. Painéis de notas por propriedade: skill `obsidian-bases` (`study/00-study-dashboard.base`).
- Rascunho longo, `[?]` para resolver ou comando para conferir contra a página: skill `review-brain` (agente Haiku para o rascunho, `source_check.py` para a conferência literal).

## Examples

Exemplo de pedido: estuda Cilium Network Policies. Resultado esperado: nota em `study/cilium/cilium-network-policies.md`, fontes oficiais com data de acesso e links para os conceitos ligados.

```
Pedido: o que eu já estudei sobre SPIRE?
Saída curta: o estudo de SPIRE está consolidado em study/spire/spire.md; a próxima fonte recomendada é a página oficial de attestation.
```

## Prerequisites

- Cofre local configurado com os modelos `_templates/study.md`, `source.md` e `study-plan.md`.
- Acesso ao ai-memory (`memory_query`, `memory_write_page`, `memory_patch_page`).
- Pesquisa em fontes oficiais (WebSearch/WebFetch) ou arquivo local para ler a fonte de verdade.

## Limitations

- Não guarda transcrição, PDF nem vídeo; guarda conclusão e ponteiro.
- Não inventa autor, data, número nem saída de comando; incerteza fica com `[?]`.
- Não cria nota duplicada: se o conceito existe, atualiza o arquivo existente.
- Não escreve nota de aula nem escolhe o que estudar depois; isso fica para a `professora` e para o planejamento.

## Troubleshooting

- **Error: fonte não pôde ser lida.** Causa: link quebrado, paywall ou PDF sem texto. Solução: diga o que falhou e não invente conteúdo.
- **Error: dois conceitos no mesmo arquivo.** Causa: pedido agrupou tecnologias independentes. Solução: valide e separe um arquivo por conceito antes de gravar.
- **Error: contradição entre fontes.** Causa: a fonte nova discorda da nota existente. Solução: registre as duas posições com fonte e data, sem trocar o texto em silêncio.
