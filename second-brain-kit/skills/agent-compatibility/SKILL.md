---
name: agent-compatibility
description: >-
  Use when auditar se o repositório omarchy-brain-voice está utilizável por agentes: boot, loop de validação, documentação, CLI e guardas conferem com a realidade. Not for study-brain ou project-brain.
metadata:
  author: omarchy-brain-voice
  tags: [dev, audit, agents]
---

# Compatibilidade do repositório com agentes

Ideia adaptada do plugin `agent-compatibility` (cursor/plugins), reescrita para o `omarchy-brain-voice` e sem depender do Cursor.

Um agente só trabalha bem num repo se consegue: (1) clonar e deixar o projeto de pé sem adivinhação, (2) validar uma mudança pequena num loop curto e offline, (3) confiar no que o README/CONTRIBUTING/docs dizem. Esta skill audita esses três pilares contra o código atual.

## Purpose

Verificar, executando de verdade, se um agente consegue entrar, rodar, validar e documentar o `omarchy-brain-voice` sem conta, chave de API, microfone, desktop ou conhecimento tácito — e devolver uma lista curta de correções priorizadas.

## Quando usar

- O usuário pede auditoria de "experiência do agente", do onboarding de dev ou se o repo está fácil de contribuir.
- Depois de mudança grande em CLI, instalador, CI, `CONTRIBUTING.md`, `AGENTS.md` ou skills do kit.
- Quando um agente falhou ao seguir as instruções documentadas: comece por reproduzir o comando que falhou.

## O que conferir

1. **Boot (do zero ao primeiro comando).** Em venv limpo: `python -m venv .venv`, instalar `-e '.[dev]'`, rodar `omarchy-brain-voice --help` (sem TTY). Instalar o pacote **não** deve exigir desktop, Hyprland, systemd, mic nem internet além do pip. `./install.sh` e `tools/bootstrap-claude-engine.sh` podem ter pré-requisitos de desktop — inspecione antes; `tools/bootstrap-claude-engine.sh --dry-run` mostra o que faria, e **não** execute instalador que mexe em `~/.config`, binds ou systemd sem autorização.
2. **Loop de validação.** Os comandos de `CONTRIBUTING.md` funcionam? `python -m unittest discover -s tests` roda offline e rápido? `python3 tools/check_quality.py --all` (via uvx) e `shellcheck` estão documentados com o comando certo? O loop mínimo (um teste de módulo + lint de arquivo) é leve o bastante para iterar?
3. **Documentação x realidade.** Comandos, flags, caminhos e nomes citados em `README.md`, `CONTRIBUTING.md`, `docs/*.md`, `second-brain-kit/README.md` e `CLAUDE.example.md` existem no código/CLI (`--help`, `cli.py`, `config.example.toml`). O README do kit descreve os mesmos nomes de arquivo/pastas que `install.sh` e `bootstrap-claude-engine.sh` usam?
4. **Instruções e guardas do projeto.** `AGENTS.md` está coerente com o CI (`.github/workflows/ci.yml`): checagens de privacidade, segredos, lint, testes e shell. As skills do kit têm `name` igual ao diretório e frontmatter válido? `tests/test_project_guards.py` e `tests/test_claude_skills.py` passam?
5. **CLI.** Todo subcomando tem `--help` utilizável sem TTY; erro de uso sai com código diferente de zero e diz o que fazer; `status --json` devolve JSON válido (ou erro explicando como o daemon sobe); nada bloqueia esperando input escondido; nenhuma credencial vai em argv.
6. **Segurança de execução por agente.** Comandos de doctor/map/intents/log/web não exigem segredo; não imprimem token/config pessoal; leitura de arquivo confinada ao workspace; nenhum teste da suíte usa dado real ou rede.

## Como auditar

- Trabalhe em diretório temporário/venv quando puder; não altere config global, vault real (`~/vault/secondbrain` ou o caminho configurado), bindings ou serviços.
- Para cada dimensão, registre: comando executado, saída literal curta, status (ok / atrito / quebrado).
- Prefira executar a ler: só marque "ok" depois de rodar o comando documentado. Se algo não puder rodar no ambiente (ex.: sem GPU/Hyprland), diga o motivo e audite por inspeção, sem penalizar.
- Compare o texto documentado com o comportamento real; não presuma que está certo porque está no README.

## Formato da saída

Responda curto, sem nota inventada. Estrutura fixa:

```
Boot: ok | atrito | quebrado — <1 linha>
Validação: ok | atrito | quebrado — <1 linha>
Docs: ok | atrito | quebrado — <1 linha>
CLI: ok | atrito | quebrado — <1 linha>
Guardas: ok | atrito | quebrado — <1 linha>

Top fixes (priorizado, por impacto real)
- <arquivo:linha ou comando> — <o que quebra> — <correção>
```

Se não houver achado, escreva "Sem achados" e liste o que foi executado.

## Guardrails

- Auditoria é leitura + execução local segura: não aplique correções sem o usuário pedir (e, se aplicar, respeite `AGENTS.md`: teste antes de fechar, nada de dado pessoal em arquivo público).
- Não rode gitleaks/histórico completo nem publique relatório com saída que contenha segredo; use `tools/check_public_files.py --staged` só quando os arquivos estiverem staged.
- Não abra config real, `.env`, vault pessoal nem tokens para "conferir"; se precisar saber se um arquivo existe, teste existência sem ler conteúdo.
- Não baixe dependências globais nem `sudo` durante a auditoria; use uvx/venv temporário e registre se faltar ferramenta.
