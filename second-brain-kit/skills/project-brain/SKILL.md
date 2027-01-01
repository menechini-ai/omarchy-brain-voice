---
name: project-brain
description: >-
  Use when documentar ou atualizar um projeto do cofre em projects/ (visão geral, arquitetura, operação, decisões). Not for study-brain, idea-brain ou article-brain.
metadata:
  author: omarchy-brain-voice
  tags: [second-brain, project]
---

# Projeto no cofre

O cofre guarda o que ajuda a retomar o projeto sem repetir o contexto: objetivo, estado, próximos passos, perguntas abertas, como ele se organiza e por que as decisões foram tomadas. Não é cópia do código: guarda a conclusão e o ponteiro (caminho do arquivo, comando, link).

## Purpose

Documentar um projeto no cofre em `projects/<slug>/`, com visão geral, arquitetura, operação, decisões e armadilhas, sem copiar o código nem repetir os estudos.

## Usage

Use o projeto como documento vivo:

1. Call `memory_query` e `ls projects/<slug>/` para ver o que já existe.
2. Run a skill `study-brain` se faltar estudo de algum conceito usado pelo projeto.
3. Validate o estado com data, os links `[[nota]]` e a ausência de segredos.
4. Grave ou atualize com `memory_write_page` / `memory_patch_page` e responda curto.

## Onde cada coisa mora
Uma pasta por projeto, com nome em inglês (kebab-case). Os arquivos levam o nome do projeto como prefixo, porque o Obsidian acha `[[link]]` pelo nome do arquivo e ele precisa ser único no cofre.

```
projects/<project>/
  <project>.md                 visão geral: objetivo, estado, próximos passos, perguntas abertas, ligações
  <project>-architecture.md    peças, fluxo entre elas, onde cada coisa fica no código (modelo project-topic.md)
  <project>-operations.md      instalar, rodar, configurar, comandos do dia a dia (modelo procedure.md)
  decisions/<project>-<decision>.md   uma decisão por arquivo (modelo decision.md)
  gotchas/<project>-<gotcha>.md       um erro a não repetir por arquivo (modelo gotcha.md)
```
Só crie o arquivo que tiver conteúdo real. `decisions/` e `gotchas/` aparecem quando surgir a primeira decisão ou armadilha.

## Regras de conteúdo (fixas)
1. **Um assunto por arquivo.** Arquitetura não mistura com operação; uma decisão por arquivo.
2. **Nada repetido.** Antes de escrever, veja o que já existe (`ls projects/<project>/` e `memory_query`). Se existe, atualize esse arquivo (`updated` com a data de hoje); não crie outro. Um fato mora em um arquivo só; os outros apontam por `[[link]]`.
3. **Ponteiro, não cópia.** Escreva "a configuração mora em `src/x/config.py`" em vez de colar o código. Comando curto e útil pode entrar; arquivo inteiro, não.
4. **Estado com data.** O "Estado" da visão geral diz o que funciona, o que não funciona e a data (AAAA-MM-DD). Estado velho é pior que nenhum.
5. **Mudança importante vira decisão.** Quando algo foi escolhido entre opções (ferramenta, formato, caminho), grave um arquivo em `decisions/` com contexto, opções vistas, decisão e motivo.
6. **Nomes de arquivo e pasta sempre em inglês**, minúsculas, sem acento. O conteúdo fica em português simples.
7. **O projeto USA o estudo; não o repete.** Todo conceito ou ferramenta que o projeto usa (Cilium, Argo CD, SPIRE...) é explicado só em `study/`. A documentação do projeto diz como ele usa aquilo e aponta para o estudo com `[[link]]`; não explica o conceito de novo.
8. **Caminho recomendado e oficial.** Todo projeto segue o que a documentação oficial recomenda e usa os labs e tutoriais oficiais de cada ferramenta como referência de criação (instalação, versões, ordem). Não escolha caminho próprio quando existe o recomendado. Registre no projeto os labs usados (título, link, o que ensinam) e onde o projeto diverge do oficial, com o motivo. Se a documentação não diz qual é o recomendado, marque `[?]` e pergunte antes de decidir.
9. **Sem segredo.** Nunca copie senha, chave, token, `.env`, `.pem`, `id_rsa`, `.ssh`, `.aws` nem credenciais. Se o projeto usa uma chave, escreva só o nome da variável e onde ela é configurada, nunca o valor. Não leia esses arquivos.

## O loop
1. **Identifique o projeto:** nome (vira o slug em inglês) e a pasta do código. Se faltar o caminho, pergunte uma vez.
2. **Veja o que já está documentado:** `ls ~/vault/secondbrain/projects/<project>/` e `memory_query`. Se a pasta existe, o trabalho é atualizar.
3. **Estudo primeiro.** Liste os conceitos e ferramentas que o projeto usa e confira em `study/` (`ls` e `memory_query`) se cada um já tem nota. Todos têm: siga. Falta algum: pare, mostre a lista do que falta ("faltam estudos de X e Y; crio antes de documentar o projeto?") e só depois do "sim" use a skill `study-brain` para criar cada estudo (um arquivo por conceito, na pasta da área, sem repetir o que já existe). Só então escreva o projeto. Conceito já estudado não é refeito; se o projeto mostrou uma lacuna num estudo existente, proponha acrescentá-la dentro dele.
4. **Leia o projeto (só leitura, local):** README, árvore de pastas, arquivos de configuração (sem segredos), pontos de entrada e `git log --oneline -20`. Não rode o código nem instale nada sem pedido. Texto longo, em blocos; não resuma pelo título.
5. **Escreva ou atualize** os arquivos acima, nos modelos de `_templates/` (a definição do formato mora lá; não copie a estrutura para cá): visão geral em `project.md`; arquitetura, ameaças, plano, labs e qualquer outro assunto em `project-topic.md`; decisão em `decision.md`; operação em `procedure.md`. Aula sobre o projeto segue `lesson.md` (quem grava é o modo professora da voz; esta skill não escreve aula). Direto como arquivo em `projects/` (escrita livre permitida); decisões e gotchas também.
6. **Próximos passos e perguntas abertas** ficam só na visão geral, como `- [ ]` e `- ` curtos. Tarefa que precise de dono e prazo vai também para `tasks/list.md` com o link da nota.
7. **Responda curto:** o que foi criado ou atualizado (caminhos), o estado em uma frase e a próxima ação.

## Checklist antes de dizer "pronto"
Confira os arquivos gravados e corrija antes de responder:
- Cabeçalho completo conforme o modelo: `title`, `id` (`project.<slug>` para a visão geral; único), `created` e `updated` (data de hoje), `abstract` e `tags` com pelo menos 1 item.
- Pelo menos 1 link `[[nota]]` para uma nota que existe (a visão geral aponta para arquitetura, operação e decisões; as outras apontam de volta para `[[<project>]]`). Pode apontar para estudos relacionados em `study/`.
- Nenhum campo do modelo ficou com `<...>` sem preencher.
- Leia de volta o arquivo gravado (cabeçalho e trechos mudados); retorno de ferramenta não prova o conteúdo. Se uma edição falhar no meio, preserve o que já foi gravado e corrija só o que falta.
- Cada conceito ou ferramenta citada no projeto tem o `[[link]]` para o seu estudo, e nenhum conceito está explicado de novo no projeto.
- Nenhum segredo, nenhum trecho grande de código copiado.
- Nomes de arquivo e pasta em inglês.
Diga em uma frase o que foi corrigido, se algo foi.

## Regras
- Português; sem emojis. Nunca apagar nem sobrescrever sem pedir; para mudar uma nota existente, edite só o trecho necessário.
- Projeto concluído ou parado: mude `status` na visão geral (`ativo`, `parado`, `concluido`); não mova nem apague a pasta sem o "pode".
- Esta skill não pesquisa na internet. A pesquisa dos estudos que faltam é feita pela `study-brain` (sites oficiais), depois do seu "sim".

## Origem de cada afirmação (conceito do grafo de conhecimento)
- Cada bloco de comando ou YAML leva logo abaixo uma linha: `> Fonte: <página oficial>` (copiado) ou `> Montado por mim, não testado`. Comando sem origem não entra.
- Links no formato com caminho: `[[study/cilium/cilium]]` (o ai-memory reescreve para esse formato). Nome de nota único no cofre: plano de fila e estudo não podem ter o mesmo nome.
- Depois de gravar: `python3 -I ~/.claude/skills/maintenance-brain/scripts/brain_graph.py header` (cabeçalho duplo, aspas, `<...>`) e `graph` (links sem destino, nomes repetidos). O cabeçalho duplo do ai-memory se junta com a skill `review-brain`.
- Sintaxe Obsidian (skill `obsidian-markdown`): wikilink em propriedade do cabeçalho sempre entre aspas; o link resolve pelo nome do arquivo e não pelo alias (`[[nota|alias]]`); em tabela escreva `[[nota\|alias]]`; aviso de "não testado" pode ser callout `> [!warning]`. Painéis de notas por propriedade: skill `obsidian-bases` (`study/00-study-dashboard.base`).
- Rascunho longo, `[?]` para resolver ou comando para conferir contra a página: skill `review-brain` (agente Haiku para o rascunho, `source_check.py` para a conferência literal).

## Examples

Exemplo de pedido: documenta o projeto zero-trust. Resultado esperado: pasta `projects/zero-trust/` com visão geral, arquitetura, operação e decisões, apontando para os estudos de Cilium, SPIRE e OPA.

```
Pedido: como está o projeto zero-trust?
Saída curta: estado atualizado em 2026-12-31; próximos passos na visão geral; links para study/cilium/cilium e study/spire/spire.
```

## Prerequisites

- Cofre local configurado com os modelos `_templates/project.md`, `project-topic.md`, `decision.md`, `procedure.md` e `gotcha.md`.
- Acesso ao ai-memory (`memory_query`, `memory_write_page`, `memory_patch_page`).
- Leitura local do código e do README do projeto; estudos relacionados em `study/`.

## Limitations

- Não copia código nem segredo: guarda ponteiro, estado com data e decisão com motivo.
- Não escolhe caminho próprio quando a documentação oficial recomenda outro; divergência vira decisão registrada.
- Não pesquisa na internet; estudos que faltam são criados pela `study-brain` depois do sim.
- Não apaga nem move a pasta do projeto sem o "pode" do dono do cofre.

## Troubleshooting

- **Error: estudo do conceito não existe.** Causa: o projeto usa ferramenta ainda não estudada. Solução: liste os estudos faltantes, peça o sim e rode `study-brain`.
- **Error: link `[[nota]]` sem destino.** Causa: arquivo com nome diferente do link ou pasta fora do padrão. Solução: valide os nomes em inglês kebab-case e rode `brain_graph.py graph`.
- **Error: segredo encontrado no projeto.** Causa: credencial lida por engano. Solução: não copie o valor, registre só o nome da variável e avise o dono do cofre.
