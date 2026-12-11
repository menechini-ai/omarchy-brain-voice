---
title: <título legível da nota>
id: <tema-em-kebab>.<slug>   # único no cofre, ex.: sre.golden-signals
kind: article
tier: semantic
pinned: false
tema: "<área: SRE | AI | outro>"
nivel: <básico | intermediário | avançado>
status: rascunho   # rascunho | revisado | testado | publicado
confidence: medium   # low | medium | high; high só com os comandos conferidos no site oficial
created: <AAAA-MM-DD>
updated: <AAAA-MM-DD>   # atualizar a cada mudança
aliases: []   # outros nomes que levam a esta nota (ex.: k8s)
abstract: <o que o leitor aprende e constrói, em uma frase>
publico: "<para quem é, ex: quem já usa Kubernetes e nunca ouviu falar de SPIFFE>"
origem:   # o artigo não tem matéria própria: usa o estudo (conceitos) e o projeto (desenho, decisões, roteiro)
  estudos: ["{{conceito-1}}", "{{conceito-2}}"]   # um por conceito usado; cada um existe em study/
  projeto: "{{slug}}"   # opcional; visão geral em projects/<slug>/. Sem projeto, o artigo usa só os estudos
  aula: "{{AAAA-MM-DD-tema}}"   # opcional, em lessons/
testado: false   # vira true só quando cada comando foi rodado de verdade
fontes:
  - titulo: <título>
    url: <link>
    acesso: <AAAA-MM-DD>
tags: []
---
# <Título: "Como <fazer algo concreto> com <ferramentas>">

> Modelo de artigo técnico (estrutura inspirada em tutoriais longos do freeCodeCamp: problema real,
> conceito antes da prática, passo a passo com saída esperada, teste negativo e limpeza).
> Alvo: 2.500 a 5.000 palavras. Escreva em português simples; cada termo técnico explicado UMA vez.
> De onde vem cada parte: conceitos vêm do ESTUDO (resumido, com {{link}}; não copie o estudo inteiro);
> desenho, decisões e ordem de montagem vêm do PROJETO (`<slug>-architecture`, `decisions/`, `<slug>-rollout-plan`
> ou equivalente); comandos vêm da documentação e dos labs OFICIAIS (o projeto lista em `<slug>-official-labs`).
> Falta estudo de um conceito? Crie o estudo primeiro (skill study-brain). Falta o projeto? Escreva só com os estudos.
> Tempo verbal: presente para explicar, imperativo para os passos ("salve", "rode").

## Gancho
<um cenário concreto de 1 a 2 parágrafos em que o problema dói, SEM definição ainda. Ex: "a regra liberava o IP X, que agora é outro serviço". Termine dizendo o que o leitor vai construir>

## O que você vai aprender
- <3 a 5 resultados verificáveis, no formato "ao final você terá/saberá...">

## Pré-requisitos
- <ferramenta ou versão exata, com como conferir: `comando --version`>
- <conhecimento prévio; aponte para a nota de estudo ou para a fonte onde aprender>
- <recursos: máquina, memória, conta; custo, se houver>

## O problema
<por que o jeito antigo falha, com um exemplo real e uma consequência. 3 a 6 parágrafos. Sem solução ainda>

## Os conceitos
<um subtítulo (###) por conceito, do mais básico ao mais novo. Cada um: definição em uma frase, uma analogia do dia a dia, e o formato real quando houver (ex: um ID, um certificado). Vem do "O que é" e "Como funciona por dentro" do estudo: resuma o necessário para seguir o passo a passo e aponte para o estudo com {{link}} para quem quer o aprofundamento>

### <Conceito 1>
Ver o estudo: {{conceito-1}}
### <Conceito 2>
Ver o estudo: {{conceito-2}}

## Como as peças se encaixam
<fluxo completo, quem fala com quem e em que ordem, como lista numerada ou desenho em texto (A -> B -> C). Uma única visão geral antes de começar a prática. Com projeto, parta da arquitetura dele e aponte: {{slug}}-architecture>

## Escolhas do projeto
<só quando há projeto: o que foi decidido e por quê, uma linha por decisão, cada uma com {{link}} para `decisions/`. O leitor entende por que este caminho e não outro>
- <escolha>: <motivo em uma linha> ({{slug}}-{{decisao}})

## Demo 1: <montar o ambiente>
<dizer o que esta demo entrega e o que será conferido no fim. Com projeto, siga a ordem de montagem dele ({{slug}}-rollout-plan) e o caminho recomendado pela documentação oficial; cada comando traz o link do lab ou da página oficial de onde veio>

### Passo 1: <ação>
<por que fazer> 
```bash
<comando>
```
Saída esperada:
```text
<saída real, cortada se for longa>
```

### Passo 2: <ação>
<explique cada flag ou campo novo, em lista, uma linha por item. Avise a armadilha do passo ("não use X aqui porque...")>

### Passo N: Verifique a instalação
<comando que prova que está de pé, com a saída esperada e o que olhar nela>

## Demo 2: <usar o recurso principal>
### Passo 1: Linha de base
<mostre o comportamento ANTES da mudança, para o leitor ver a diferença>

### Passo 2: Aplique a mudança
```yaml
<arquivo completo, com nome do arquivo antes do bloco>
```

### Passo 3: Verifique que o caso bom funciona
### Passo 4: Teste negativo
<prove que o caso ruim é barrado: mostre o que deve falhar e como a falha aparece (erro, código de saída, tempo esgotado)>

### Passo 5 (opcional): Observe por dentro
<ferramenta de observação, para quem quer ver o que aconteceu>

## Onde costuma dar errado
- **Sintoma:** <o que aparece> — **causa:** <por quê> — **como resolver:** <passo>

## Conclusão
<recapitulação em prosa curta: a ideia central e o que mudou na prática. Sem propaganda>

## Limpeza
```bash
<comandos para remover tudo o que foi criado, na ordem inversa>
```

## Próximos passos
- <o que estudar ou construir depois, com link; inclua os `[?]` do projeto que ainda faltam resolver>

## Fontes
<links oficiais com uma linha do que cada um trouxe; marque "não oficial" quando for o caso; nunca colar texto bruto. Os estudos e o projeto entram em `origem`, não aqui>

## Notas do autor (apagar antes de publicar)
- **Testado em:** <data, versões, sistema> ou "NÃO testado: comandos copiados da fonte [?]"
- **Dúvidas abertas:** <o que a fonte não cobriu; marque incerteza com [?]>
- **Checklist:** [ ] cada conceito aponta para o seu estudo  [ ] desenho e decisões vêm do projeto, sem inventar  [ ] cada comando rodou  [ ] saídas são reais  [ ] versões conferidas no site oficial  [ ] termos explicados uma vez  [ ] sem senha, chave ou token  [ ] texto próprio (nada copiado da fonte)
