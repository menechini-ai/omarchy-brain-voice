---
name: verify-with-evidence
description: >-
  Use when corrigir bug ou mudar comportamento e precisar provar o resultado com evidência real: reproduzir antes, achar a causa raiz e mostrar teste que falha antes e passa depois. Not for study-brain ou review-brain.
metadata:
  author: omarchy-brain-voice
  tags: [dev, tests, verification]
---

# Verificação com evidência

Ideia adaptada das skills `principle-prove-it-works` e `verify-this` do pstack (cursor/plugins), reescrita para o `omarchy-brain-voice`.

Sucesso não é o que o agente achou que aconteceu: é o que foi executado e lido de volta. Retorno "ok", achismo e teste que não podia falhar não provam nada.

## Purpose

Provar que uma correção ou mudança de comportamento funciona de fato, com reprodução antes, causa raiz explícita, teste que falha antes de passar depois e saída literal do que foi rodado.

## Quando usar

- Correção de bug (fala errada, sessão que não fecha, tarefa travada, comando do CLI que falha).
- Mudança de comportamento em `src/omarchy_brain_voice/` (`claude_engine.py`, `sessao.py`, `session.py`, `tasks.py`, `task_worker.py`, `tools/policy.py`, `security.py`).
- Alteração em `install.sh`, `tools/bootstrap-claude-engine.sh` ou outro script de shell.
- Antes de declarar "pronto", "funcionando" ou "testado".

## O loop

1. **Reproduza antes de mexer.** Rode o menor comando ou teste que mostra o problema e guarde a saída (antes). Se não consegue reproduzir, diga o que falta — não "corrija no escuro" nem enfraqueça a verificação para passar.
2. **Nomeie a causa raiz.** Diga em uma frase qual linha/condição causa o sintoma. Se a hipótese mudar no meio do caminho, registre a mudança em vez de esconder.
3. **Mudança mínima.** Corrija a causa, não o sintoma: nada de `sleep`, retry ou `except` que esconde o erro sem resolver o que falhou. Preserve abstrações e limites existentes (política, confirmação, sandbox, modos de turno, redaction).
4. **Teste que falha antes e passa depois.** O teste tem que exercitar o comportamento pelo caminho real:
   - Python: teste novo em `tests/`; rode `python -m unittest tests.test_<area> -v` e confira que ele falha sem a correção (quando possível, desfaça mentalmente ou temporariamente a linha alterada e veja o vermelho).
   - Ferramentas/janela/página: mock explícito de subprocesso, desktop, áudio e rede — o teste da suíte é offline e não depende de microfone, tela, conta ou chave.
   - Corrida/lock: use `threading.Barrier`/`Event` e timeout curto; não use `sleep` como sincronização.
   - Shell: `bash -n` no arquivo e `shellcheck -x`; teste de comportamento em `tests/` quando o script tiver lógica exercitável.
5. **Rode a suíte relevante e releia o resultado.** `python -m unittest discover -s tests` antes de fechar; a saída literal do antes/depois entra no relatório.
6. **Se algo não pôde ser rodado, diga.** "Não rodei X porque Y" vale mais que fingir cobertura. Ambiente sem desktop, sem daemon e sem chave é o esperado para a suíte — não é desculpa para não rodar os testes offline.

## Comandos de verificação do repositório

| O que provar | Comando |
| --- | --- |
| Suíte inteira offline | `python -m unittest discover -s tests` |
| Um módulo | `python -m unittest tests.test_sessao -v` |
| Qualidade Python (ruff, bandit, vulture, pyright) | `python3 tools/check_quality.py --all` |
| Publicação/privacidade (staged) | `python3 tools/check_public_files.py --staged` |
| Whitespace do diff | `git diff --cached --check` |
| Shell | `bash -n install.sh uninstall.sh share/install-paths.sh tools/bootstrap-claude-engine.sh` e `shellcheck -x` nesses arquivos e em `.githooks/pre-commit`, `.githooks/pre-push` |
| CLI de pé | `omarchy-brain-voice --help` e o subcomando exercitado sem TTY (`< /dev/null`) |

Não invente saída de comando: cole o trecho literal, curto, do que rodou, ou diga que não rodou.

## Armadilhas neste projeto

- **Reler, não confiar no retorno.** Escrita em vault, painel QML, settings ou clipboard: leia o arquivo/estado de volta; `ok` de função só diz que a chamada voltou.
- **Nota é escrita pelo daemon**, não pelo modelo (`sessao.py`): teste a renderização/gravação no código, não só o prompt.
- **Modos de turno são travados em código** (`claude_engine.py`): um teste que só olha o texto do prompt não prova a ferramenta negada; confira a lista de ferramentas do turno como em `tests/test_sessao.py`.
- **Estado de sessão é compartilhado por threads** (`_LOCK` em `sessao.py`): mudou fluxo de resumo parcial, encerramento ou recuperação? Cubra com teste concorrente e idempotente.
- **Privacidade faz parte da correção:** fixture sintética, sem conversa real, caminho pessoal, e-mail ou token. Se tocar `second-brain-kit/`, rode `python3 tools/check_public_files.py --staged` com os arquivos staged.
- **Não relaxar controle de produção para o teste passar.** Corrija o ambiente/fake do teste (`tests/fixtures/`, mocks), nunca o gate de política, o sandbox ou a confirmação.

## Formato do relatório

- **Sintoma e reprodução (antes):** comando/entrada e saída relevante.
- **Causa raiz:** arquivo:linha e por quê.
- **Mudança:** arquivos tocados, em uma linha cada.
- **Prova (depois):** teste que falha antes/passa depois e saída resumida; suíte inteira rodada.
- **Limites:** o que não foi possível rodar/verificar e por quê.
