---
name: cli-for-agents
description: >-
  Use when criar ou revisar comandos do CLI omarchy-brain-voice para uso por agentes: flags não interativas, --help com exemplos, erros acionáveis, idempotência, --dry-run e saída estável. Not for study-brain ou project-brain.
metadata:
  author: omarchy-brain-voice
  tags: [cli, agents, dev]
---

# CLI para agentes

Ideia adaptada do plugin `cli-for-agent` do marketplace do Cursor, reescrita para o `omarchy-brain-voice` e sem depender do Cursor.

O CLI é uma interface de agente tanto quanto de humano. Um agente não vê a tela, não aperta setas e não adivinha campo obrigatório: todo subcomando precisa caber numa invocação sem TTY, com erro que diz o que fazer. O painel, o systemd, os atalhos de voz e os testes já são chamadores não humanos — o agente é só mais um.

## Purpose

Projetar e revisar os comandos de `src/omarchy_brain_voice/cli.py` (e os exemplos em `README.md`, `docs/` e `share/`) para que um agente consiga descobrir, executar e conferir o resultado sem interação humana.

## Quando usar

- Adicionar ou mudar um subcomando, flag ou `--help` em `cli.py`.
- O usuário reclamou de comando que trava, pergunta algo ou falha sem dizer como corrigir.
- Escrever instruções de uso em skills, `CLAUDE.example.md` ou docs que um agente vai executar.

## Regras

1. **Não interativo primeiro.** Todo valor vem de flag, argumento, variável de ambiente ou `stdin`. Se a flag faltar, o comando pode cair em modo interativo — nunca o contrário. O `run` é exceção: é o daemon em primeiro plano, documentado como tal.
2. **Descoberta incremental.** O comando raiz lista os subcomandos; cada subcomando tem o seu `--help` com as próprias flags e exemplos. Não despeje o manual inteiro em todo erro.
3. **`--help` com exemplos reais.** Cada subcomando mostra pelo menos uma invocação copiável e verdadeira (`omarchy-brain-voice status --json`, `omarchy-brain-voice listen ask "o que foi decidido?"`, `omarchy-brain-voice task submit request.json`).
4. **`stdin` e pipelines quando fizer sentido.** Aceite `-` ou `--stdin` para texto/JSON grande em vez de pedir argumento gigante. Saída de máquina que deve ser consumida por script: JSON puro e estável, sem cor nem texto decorativo.
5. **Falhar rápido e dizer o próximo passo.** Erro de uso: mensagem curta com a flag que falta e um exemplo correto; código de saída diferente de zero. Não espere entrada em prompt escondido.
6. **Idempotência.** O mesmo comando repetido com segurança não pode duplicar efeito: `listen toggle` duas vezes volta ao estado inicial de propósito, `listen stop` já parado é no-op claro, `task submit` com a mesma `request_key` devolve a tarefa original. Diga "já estava assim" em vez de fingir trabalho novo.
7. **Ação irreversível ou destrutiva.** Ofereça `--dry-run` (planos, instalação, mudanças em arquivo de usuário) e `--yes`/`--force` só como opt-in explícito do agente; o padrão seguro dos humanos continua sendo confirmação. Nunca peça senha/token em flag que aparece em `ps`, histórico ou log.
8. **Estrutura previsível.** Use o padrão `recurso verbo` ou o já existente no CLI (`listen <ação>`, `settings get|set|restart|toggle`, `task submit|status|list|read|cancel|resume`). Não crie outra convenção no mesmo binário.
9. **Saída de sucesso útil.** Devolva o que o próximo passo precisa: IDs, estado, caminho do log ou do artefato, mensagem de erro real. Nada de "ok" sem prova quando há algo a conferir.
10. **Falha e estado do daemon.** `listen`, `settings` e `status` dependem do socket de controle: erro de daemon ausente ou fora do ar precisa dizer isso em uma frase e o comando que sobe o serviço, não um traceback cru.

## Aplicação no omarchy-brain-voice

- Fonte do comportamento: `src/omarchy_brain_voice/cli.py` e os módulos que ele chama (`session.py`, `settings.py`, `tasks.py`, `intents.py`). Não duplique a lógica de negócio no help nem nos exemplos.
- O pacote já tem `--version`, `--config` e `-n/--dry-run` no parser raiz: siga essa gramática e não invente uma segunda.
- Testes existentes do CLI ficam em `tests/test_intents.py`, `tests/test_plan.py`, `tests/test_tasks.py`, `tests/test_settings_panel.py` e relacionados: mudou flag, estenda o teste do comando no mesmo lugar.
- Para agente em `claude -p` ou skill: prefira executar e ler a saída a explicar o comando; se um comando só funciona com desktop/voz/daemon no ar, diga o requisito antes de mandar rodar.

## Fluxo de revisão

1. Rode `omarchy-brain-voice --help` e `omarchy-brain-voice <subcomando> --help` sem TTY (`< /dev/null`, `setsid` ou subprocesso fechado) para ver o que um agente realmente vê.
2. Liste cada subcomando tocado e confira: entrada por flag/stdin? erro acionável? exit code? saída estável? documentado no README ou docs?
3. Corrija o mínimo no `cli.py` e adicione/estenda teste offline do comportamento (sem daemon real, sem microfone, sem rede).
4. Rode `python -m unittest discover -s tests` e, se houver mudança de help/uso no README, confira a documentação.

## Checklist

- [ ] Nenhum subcomando novo trava esperando entrada quando não deveria.
- [ ] `--help` de cada subcomando tem exemplo copiável e verdadeiro.
- [ ] Erro de uso sai com mensagem e código diferentes de zero, sem traceback.
- [ ] Agente consegue verificar o resultado pela saída (JSON/ID/caminho/estado).
- [ ] Repetir o comando é seguro ou explícito.
- [ ] Ação destrutiva tem `--dry-run` ou confirmação que o agente precisa passar de propósito.
- [ ] Token, senha e dado pessoal não vão em argumento de linha de comando nem em log.

## Saída esperada

Responda curto: o que mudou no comando, como um agente confirma o resultado (comando + saída), os testes rodados e o que não foi possível verificar.
