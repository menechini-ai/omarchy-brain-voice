---
name: rigorous-review
description: >-
  Use when revisar branch, diff ou PR deste repositório com foco em correção, segurança, privacidade e regressões; emite achados com arquivo:linha e severidade. Not for review-brain (revisão de notas do cofre).
metadata:
  author: omarchy-brain-voice
  tags: [review, security, dev]
---

# Revisão rigorosa de código

Ideia adaptada das skills de revisão do thermos e do cursor-team-kit (cursor/plugins), reescrita para o `omarchy-brain-voice` e para o `AGENTS.md` daqui.

Revisão é auditoria em leitura: procura o que quebra de verdade no diff, com evidência no código e sem virar gosto pessoal. Quem corrige é quem pediu a revisão, salvo pedido explícito de patch.

## Purpose

Revisar um branch, diff ou PR deste repositório quanto a correção, concorrência, segurança, privacidade/publicação, cobertura de regressão e documentação, produzindo achados priorizados com arquivo:linha.

## Quando usar

- O usuário pede review de branch, PR ou `git diff` (antes de abrir PR ou antes de merge).
- Há dúvida se uma mudança quebra política, sandbox, privacidade ou fluxo de sessão.
- Não usar para revisar notas do cofre: isso é `review-brain`.

## Escopo

- Reporte só problemas introduzidos ou expostos pelo diff (nas linhas alteradas ou em quem depende direto delas).
- Leia o diff inteiro e o contexto de quem chama/é chamado. Rode os comandos de verificação que dão para rodar; não aprove por leitura cansada.
- Não reporte estilo que lint/format já cobre (ruff, shellcheck) sem consequência real.

## Rubrica

1. **Correção e concorrência.** Condições de corrida, check-then-act fora de lock, lock segurado durante I/O/rede/subprocesso, ordem de locks, reentrância, estado parcial em erro/timeout/crash, retry duplicando efeito, timeout sem cancelamento, `except` largo escondendo falha.
2. **Segurança e limites de política.** `tools/policy.py`, confirmação de ação sensível, redaction (`security.py`), modos de turno (`claude_engine.py`), negação de ferramentas em sessão silenciosa, sandbox bubblewrap em `tasks.py`/`task_worker.py`, caminhos confinados, permissões de arquivo/socket, `shell` com entrada não confiável, injeção em prompt/nota. Correção de teste que enfraquece um controle de produção é bloqueador.
3. **Privacidade e publicação.** Dados pessoais reais em arquivo, fixture, teste, commit ou documentação; caminho de máquina; e-mail pessoal; credencial/token; artefato privado (transcrição, captura, benchmark, log) entrando em fonte/wheel/release; bypass de `tools/check_public_files.py` ou gitleaks. Ver `SECURITY.md` e `AGENTS.md`.
4. **Regressão e guarda.** Teste removido ou afrouxado sem equivalente, cobertura perdida de comportamento/limite de segurança, teste que passa sem exercitar o caminho alterado, dependência nova sem necessidade. O `AGENTS.md` manda manter testes que protegem comportamento, falha, privacidade e segurança.
5. **Documentação e consistência.** Mudou comportamento e ficou fora de `README.md`, `CONTRIBUTING.md`, `docs/`, `second-brain-kit/README.md`, `CLAUDE.example.md`, skill ou config de exemplo? Comando/flag citado existe? `pyproject.toml`/versão/instalador/CI continuam coerentes?
6. **Shell e instalador.** `install.sh`/`uninstall.sh`/bootstrap: backup antes de editar, nada sobrescrito sem aviso, `--dry-run`, quoting, `set -euo pipefail`, idempotência, nada que apague dado do usuário.

## Processo

1. Veja o estado real: branch atual, `git status --short`, escopo (`git merge-base`/`git diff main...HEAD` ou diff staged) e PR/labels se houver.
2. Leia o diff completo primeiro; depois abra os arquivos vizinhos só onde o diff depende de contexto.
3. Rode o que for aplicável e registre o que rodou:
   `python -m unittest discover -s tests`, `python3 tools/check_quality.py --all`, `python3 tools/check_public_files.py --staged`, `git diff --cached --check`, `shellcheck` quando houver shell.
4. Para cada suspeita, confirme no código antes de reportar: qual cenário concreto quebra, em qual linha, e por quê. Sem cenário ou sem linha, não é achado.
5. Funda duplicatas e separe pré-existente (fora de escopo; no máximo uma nota) do que o diff introduziu.

## Severidade

- **Bloqueador** — quebra dado/privacidade/segurança, perda de transcrição/nota, lock/policy/sandbox enfraquecidos, regressão clara de comportamento.
- **Importante** — bug real em cenário plausível, concorrência não tratada, cobertura perdida de fluxo guardado.
- **Menor** — erro de mensagem/CLI, doc desatualizada, inconsistência sem quebra imediata.
- **Nit** — opcional; só quando vale o custo do round-trip.

## Formato da saída

Lista priorizada (bloqueador → nit), um achado por item:

```
[BLOQUEADOR] src/omarchy_brain_voice/sessao.py:123
Cenário: <o que acontece, passo a passo>
Problema: <o que está errado na linha/caminho>
Evidência: <trecho ou teste/comando que mostra>
Correção sugerida: <1-3 linhas>
```

No fim: o que foi verificado (testes/comandos rodados) e o que não deu para verificar. Se não houver achado, diga "Sem achados" e liste o que foi conferido — não invente problema para parecer útil.

## Guardrails

- Não reescreva arquivos durante a revisão, salvo se o usuário mandar aplicar.
- Não copie conversa, áudio, transcrição ou captura real para o relatório; cite arquivo e linha.
- Não use achado para sugerir desligar teste, policy, sandbox ou confirmação.
- Se o diff estiver sujo com mudança não relacionada, aponte e não amplie o escopo da revisão.
