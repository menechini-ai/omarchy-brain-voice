---
name: article-brain
description: >
  Escreve um artigo técnico longo e reproduzível (estilo tutorial do freeCodeCamp) no cofre
  ~/vault/secondbrain, sempre no modelo _templates/article.md. Use em "escreve um artigo sobre X",
  "transforma esse estudo em artigo", "vira artigo a aula de ontem", "artigo técnico de X". A matéria-prima
  é uma nota de estudo (study/) e, quando houver, o projeto (projects/) e uma aula (lessons/). Não use para estudar um conceito (skill study-brain),
  nem para ideia (idea-brain), nem para dar aula (professora).
---

# Artigo técnico no cofre

O artigo ensina o leitor a CONSTRUIR algo e conferir que funcionou. O estudo explica; o artigo guia.
Estrutura única: `_templates/article.md` (a definição do formato mora lá; não copie a estrutura para cá).

## Onde mora
- Artigo: `study/articles/<slug>.md`, gravado com `memory_write_page` (workspace `default`, projeto `secondbrain`); mudar um artigo existente: `memory_patch_page`.
- Matéria-prima, nesta ordem de autoridade:
  1. **Estudo** (`study/<area>/<conceito>.md`): dá os conceitos. Um por conceito usado; o artigo resume e aponta com `[[link]]`, não copia.
  2. **Projeto** (`projects/<slug>/`), quando existir: dá o desenho (`<slug>-architecture`), as decisões (`decisions/`), a ordem de montagem (`<slug>-rollout-plan` ou equivalente) e os labs oficiais (`<slug>-official-labs`). O artigo segue o projeto; não inventa outro caminho.
  3. **Aula** (`lessons/AAAA-MM-DD-<tema>.md`), opcional: só leitura; o quadro e as dúvidas viram rascunho.

## O loop
1. **Entenda o pedido.** Tema, público e profundidade. Se vago, entreviste como na skill `study-brain` (rodadas com resposta recomendada); se específico, pule.
2. **Busque a matéria-prima** (`memory_query` em `study/`, `projects/` e `lessons/`; leia as notas inteiras com `memory_read_page`). Se já existe artigo do tema, atualize em vez de duplicar.
3. **Sem estudo de algum conceito?** Não escreva do nada: liste os que faltam, proponha rodar `study-brain` antes (em uma frase) e espere o sim. Sem projeto, o artigo usa só os estudos; com projeto, ele é a base do desenho e do roteiro, e as decisões entram na seção "Escolhas do projeto".
4. **Se o pedido trouxe um link de referência**, leia só para tirar a ESTRUTURA e o tom. Nunca copie frases, código nem imagens: o conteúdo vem do estudo e de fontes oficiais.
5. **Valide SEMPRE cada comando, flag, versão e arquivo de configuração no site oficial** (documentação do projeto, GitHub oficial, RFC) antes de entrar no artigo; registre o link oficial na seção Fontes. Comando que só aparece em blog ou em artigo de referência e não no oficial fica fora, ou entra marcado `[?]` e "não oficial". Internet: só sites oficiais, pela pesquisa própria do agente (WebSearch/WebFetch), sem abrir navegador, como no `study-brain`. Dentro de uma aula, só depois do "sim" do aluno.
6. **Preencha o modelo inteiro**, em português simples para iniciante: cada termo técnico explicado uma vez, analogia para cada ideia difícil, passo com "saída esperada".
7. **Honestidade sobre teste.** Comando só vira "testado" se foi rodado. Rodar exige pedido do dono do cofre (custo e risco); se não rodou, deixe `testado: false`, escreva em "Notas do autor" que a saída vem da fonte e marque `[?]`. Nunca invente saída de comando.
8. **Mostre um esqueleto (títulos + 1 linha cada) antes de escrever o corpo longo** e só grave depois do "pode seguir". Artigo é grande: confirme o rumo cedo.
9. **Responda curto:** caminho da nota, tamanho, o que ficou sem teste, próximo passo (testar, revisar, publicar).

## Melhorias
Para melhorar um artigo existente, a base é o site oficial: compare o artigo com a documentação atual (versões, comandos que mudaram, recursos novos ou removidos), liste as diferenças em poucas linhas, mostre ao dono do cofre e só aplique com `memory_patch_page` depois do "pode salvar". Atualize a data de acesso das fontes oficiais conferidas.

## Qualidade (o que torna o artigo bom)
- Começa por um problema real, com cenário concreto, antes de qualquer definição.
- Conceito antes da prática; uma visão geral do fluxo antes dos comandos.
- Cada passo diz por que existe, mostra o comando e a saída esperada; cada flag ou campo novo é explicado.
- Tem linha de base (antes), caso bom, teste negativo (o que deve falhar) e limpeza.
- Armadilhas avisadas no passo onde acontecem, não só no fim.
- Conclusão em prosa, sem propaganda. Alvo: 2.500 a 5.000 palavras.

## Aula (professora)
- A professora pode ser a fonte: "vira artigo a aula de X" lê `lessons/<arquivo>.md` e usa o quadro (oque, quem, componente, fluxo, nao_usar) como esqueleto.
- Durante uma aula em voz, o artigo NÃO é escrito: a professora só propõe ao encerrar ("quer que eu vire artigo depois?"). A escrita acontece depois, em sessão de texto.
- Nunca altere o arquivo da aula nem o `aula.py`.

## Regras
- Português; sem emojis. Nada de senha, chave ou token (nem de exemplo realista: use valores fictícios óbvios).
- Nunca apagar nem sobrescrever sem pedir. Antes de reorganizar, `ai-memory commit`.
- Um fato mora em um lugar só: o artigo aponta para o estudo com `[[link]]`, não repete o aprofundamento.
- Fontes com título, link e data de acesso; fonte não oficial marcada.

## Nome de arquivo (regra fixa)
Nomes de arquivo e pasta no cofre SEMPRE em inglês, em kebab-case, minúsculas, sem acento (ex.: `observability.md`, `cilium-policies.md`, `study/cilium/`). O conteúdo continua em português; o `title` e os `aliases` podem ter o nome em português. O nome é único no cofre (o Obsidian acha `[[link]]` pelo nome do arquivo), então arquivo de uma tecnologia grande leva o prefixo dela (`cilium-networking.md`).

## Checklist antes de dizer "pronto"

Confira a nota gravada (artigo); se faltar algo, corrija com `memory_patch_page` antes de responder:
- Cabeçalho completo conforme o modelo em `_templates/`: `title`, `id` (só em estudo, artigo e fonte; único: `memory_query` pelo id), `created` e `updated` (data de hoje; ao mudar uma nota existente, atualize `updated`), `abstract` e `tags` com pelo menos 1 item.
- `confidence`: `high` só com cada comando conferido no site oficial; `testado` continua `false` até rodar de verdade.
- `origem` lista os estudos (`estudos`), o projeto (`projeto`, se houver) e a aula (se houver), cada um com `[[link]]` para nota que existe.
- Cada conceito do artigo aponta para o seu estudo; desenho, decisões e ordem de montagem batem com o projeto (nada inventado); comandos vêm da documentação e dos labs oficiais do projeto.
- Pelo menos 1 link `[[nota]]` para uma nota que existe (é o que liga a nota no grafo do Obsidian). Sem parente óbvio, linke o mapa (`study/00-study-map`) ou o estudo de origem.
- Nenhum campo do modelo ficou com `<...>` sem preencher.
Diga em uma frase o que foi corrigido, se algo foi.

## Origem de cada afirmação (conceito do grafo de conhecimento)
- Cada bloco de comando ou YAML leva logo abaixo uma linha: `> Fonte: <página oficial>` (copiado) ou `> Montado por mim, não testado`. Comando sem origem não entra.
- Links no formato com caminho: `[[study/cilium/cilium]]` (o ai-memory reescreve para esse formato). Nome de nota único no cofre: plano de fila e estudo não podem ter o mesmo nome.
- Depois de gravar: `python3 -I ~/.claude/skills/maintenance-brain/scripts/brain_graph.py header` (cabeçalho duplo, aspas, `<...>`) e `graph` (links sem destino, nomes repetidos). O cabeçalho duplo do ai-memory se junta com a skill `review-brain`.
- Sintaxe Obsidian (skill `obsidian-markdown`): wikilink em propriedade do cabeçalho sempre entre aspas; o link resolve pelo nome do arquivo e não pelo alias (`[[nota|alias]]`); em tabela escreva `[[nota\|alias]]`; aviso de "não testado" pode ser callout `> [!warning]`. Painéis de notas por propriedade: skill `obsidian-bases` (`study/00-study-dashboard.base`).
- Rascunho longo, `[?]` para resolver ou comando para conferir contra a página: skill `review-brain` (agente Haiku para o rascunho, `source_check.py` para a conferência literal).
