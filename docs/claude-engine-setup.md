# Omarchy Brain Voice com o motor `claude`: arquitetura e instalação em outro notebook

Este documento descreve o conjunto inteiro (não só o código) e como remontá-lo em outro
notebook com Omarchy. Escrito em português; nomes de arquivo em inglês.

## 1. Visão geral

Um pedido falado percorre este caminho. O áudio do microfone nunca sai do computador; só o
texto transcrito vai ao Claude.

```text
Super+Shift+V (liga/desliga escuta)
        |
   microfone -> VAD Silero (detecta voz humana, local)
        |
   Superwhisper (ditado local, offline)  -> texto
        |
   omarchy-brain-voice (daemon, serviço systemd do usuário)
        |   claude_engine.py: monta o pedido, escolhe o modo do turno
        v
   claude -p  (Claude Code CLI, login do plano, modelo Haiku)
        |   ferramentas: desktop (mcp__omarchy), memória (ai-memory),
        |   WebSearch/WebFetch (só nos turnos de pesquisa), skills do cofre
        v
   resposta em texto -> voz pt-BR (Edge online; Kokoro local como reserva)
```

Três modos por turno, conferidos no código (`claude_engine.py`):

| Modo | Libera | Nega |
|---|---|---|
| pesquisa | WebSearch, WebFetch, memória | todo o desktop |
| controle | desktop, memória | WebSearch, WebFetch, `web_search`, `close_search` |
| aula sem autorização | como controle | também as ferramentas de rede do desktop |

Há ainda o turno de **sessão silenciosa** (reunião e entrevista; ver [sessions.md](sessions.md), em inglês): só as
ferramentas `sessao_*`, leitura do cofre e memória só de leitura; nega desktop, escrita, skills e internet. O texto
ouvido é tratado como dado de terceiros. O teste `TurnoTravadoTests` confere isso montando o comando do `claude`.

`web_search` e `close_search` (que abrem janela do navegador) ficam negadas em todos os modos:
a pesquisa é sempre a do próprio agente.

### 1.1 Como o segundo cérebro, o ai-memory e o Claude se ligam

O cofre do Obsidian e o wiki do ai-memory são a MESMA pasta: o que o Obsidian mostra é o que o
ai-memory indexa e busca. O Claude da voz não lê a pasta direto; ele pede ao ai-memory pelas
ferramentas `memory_*` (MCP, o protocolo que liga o Claude a ferramentas). Nada sai do computador
nessa parte, exceto o texto da resposta, que vai à voz Edge (a reserva Kokoro é 100% local).

```mermaid
flowchart LR
    subgraph Voz["Omarchy Brain Voice (daemon)"]
        MIC["Microfone + VAD Silero<br/>(local)"] --> STT["Superwhisper<br/>(ditado local)"]
        STT --> ENG["claude_engine.py<br/>escolhe o modo do turno"]
        ENG --> TTS["Voz pt-BR<br/>Edge (online) ou Kokoro (local)"]
    end

    ENG -- "claude -p<br/>login do plano, modelo Haiku" --> CL["Claude Code"]
    CL -- "texto da resposta" --> ENG

    SK["Skills do cofre<br/>estudo, projeto, ideia, artigo<br/>(plugin só com links)"] --> CL
    CL -- "mcp__omarchy<br/>(desktop)" --> DESK["Janelas e apps<br/>do Hyprland"]
    CL -- "WebSearch e WebFetch<br/>só no turno de pesquisa" --> WEB["Sites oficiais"]
    CL -- "ferramentas memory_*<br/>(MCP)" --> AIM

    subgraph Cerebro["Segundo cérebro (mesma pasta)"]
        AIM["ai-memory<br/>127.0.0.1:49474<br/>busca texto, vetor, grafo, entidades"] <--> COFRE["Cofre / wiki<br/>study, ideas, projects,<br/>journal, tasks, inbox, lessons"]
        OBS["Obsidian<br/>(leitura e edição)"] <--> COFRE
    end
```

Regras que o diagrama resume (todas conferidas no código ou nas skills):
- **Escrita da voz:** livre só em `inbox/`, `journal/`, `tasks/` e `projects/`; conhecimento novo
  entra por `memory_write_page`; nota existente muda por `memory_patch_page`, nunca por cima.
- **Modos do turno:** pesquisa (internet e memória, sem desktop), controle (desktop e memória, sem
  internet) e aula sem autorização (sem ferramentas de rede). Ver a tabela acima.
- **Bloqueios fixos:** `rm`, `unlink`, `find -delete`, arquivos `.env`, chaves, `.ssh`, `.aws` e
  credenciais são negados, sem pedir confirmação.
- **Plano, não API:** o Claude usa o login do Claude Code; a chave de API é removida do ambiente
  do `claude` para não haver cobrança por token.

## 2. As peças e onde cada uma mora

| # | Peça | Local | Versionada? | Como recriar no notebook novo |
|---|---|---|---|---|
| 1 | Código do motor | `~/Work/brain-voice/repo` (branch `claude-engine`) | sim (git) | clonar o repositório |
| 2 | Cópia instalada | `~/.local/share/omarchy-brain-voice/{src,bin,share,omarchy}` | não (gerada) | `./install.sh` |
| 3 | Serviço e atalhos | `~/.config/systemd/user/omarchy-brain-voice.service`, `~/.config/hypr/bindings.lua` (Super+Shift+V, Super+Alt+V, Super+Alt+R) | não | `./install.sh` (responde `y` ao serviço e aos atalhos) |
| 3b | Painéis (dock, transcrição, configuração) | `~/.config/omarchy/plugins/voice.{orb,transcript,settings}`, registrados em `~/.config/omarchy/shell.json` | não | `./install.sh` (responde `y` aos painéis) e `omarchy-restart-shell` |
| 4 | Vozes e modelos | `~/.local/share/omarchy-brain-voice/{tts-venv,edge-venv,kokoro,piper,vad}` (cerca de 730 MB) | não | `./install.sh` (oferece criar quando faltam; responda `y`) ou `tools/bootstrap-claude-engine.sh` |
| 5 | Configuração | `~/.config/omarchy-brain-voice/config.toml` | não | copiar `share/config.example.toml` e ajustar a seção 5 |
| 6 | Skills e regras pessoais | `~/.claude/skills/*`, `~/.claude/CLAUDE.md` | não | copiar à mão (seção 6) |
| 7 | Cofre e memória | `~/vault/secondbrain`, servidor `ai-memory` em `127.0.0.1:49474` | não | restaurar o cofre; instalar o ai-memory |
| 8 | Dependências do sistema | Superwhisper, FFmpeg, Claude Code, Hyprland/Omarchy | pacotes | seção 3 |

## 3. Requisitos do sistema

- Omarchy com Hyprland e o comando `omarchy` (o instalador sai se não houver `hyprctl`).
- Claude Code CLI, com login do plano (`claude` autenticado). Nunca usar chave de API paga.
- Superwhisper (pacote `superwhisper-bin`) configurado em modo Offline, idioma português.
- FFmpeg (`ffmpeg` e `ffplay`).
- Preencher formulários em lote usa `run_plan` (só depende de foco e teclado; campos de navegador são conferidos por leitura exata via clipboard) e, opcionalmente, OCR de `wait_text` com `grim` + `tesseract`.
- Para clicar e rolar a tela (`click_text`, roda do mouse): `ydotool` instalado
  (`sudo pacman -S ydotool`), o usuário no grupo `input`
  (`sudo usermod -aG input "$USER"`, depois sair e entrar de novo na sessão) e o
  daemon de usuário ativo (`systemctl --user enable --now ydotool`). O Hyprland
  não tem dispatcher de clique; o `install.sh` oferece instalar e ativar tudo.
  Sem o ydotool, digitar e atalhos continuam funcionando, mas botão e campo de
  formulário não recebem clique.
- Python 3 (neste notebook, 3.14.10) e `git`.
- ai-memory instalado e rodando, com o projeto `default/secondbrain`.

## 4. Vozes e modelos (o `install.sh` oferece criar quando faltam)

O `install.sh` pergunta se deve criar vozes e modelos (~400 MB) quando ainda não existem e chama este
script; o passo a passo manual abaixo continua valendo para fazer antes, usar `--dry-run` ou
entender cada peça. Pasta de destino: `PREFIX=~/.local/share/omarchy-brain-voice`.

```bash
PREFIX=~/.local/share/omarchy-brain-voice
mkdir -p "$PREFIX"/{kokoro,piper,vad}

# Voz online (Edge), usada por padrão
python3 -m venv "$PREFIX/edge-venv"
"$PREFIX/edge-venv/bin/pip" install edge-tts==7.4.2

# Voz local (Kokoro), reserva se a Edge falhar
python3 -m venv "$PREFIX/tts-venv"
"$PREFIX/tts-venv/bin/pip" install kokoro-onnx==0.4.7 onnxruntime==1.32.0 \
    numpy==2.5.5 soundfile==0.14.0 espeakng-loader==0.2.4 phonemizer-fork==3.3.1

# Modelos (baixar e conferir o sha256 abaixo)
curl -L -o "$PREFIX/kokoro/kokoro-v1.0.onnx" \
  https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx
curl -L -o "$PREFIX/kokoro/voices-v1.0.bin" \
  https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
curl -L -o "$PREFIX/vad/silero_vad.onnx" \
  https://github.com/snakers4/silero-vad/raw/master/src/silero_vad/data/silero_vad.onnx
curl -L -o "$PREFIX/piper/pt_BR-faber-medium.onnx" \
  https://huggingface.co/rhasspy/piper-voices/resolve/main/pt/pt_BR/faber/medium/pt_BR-faber-medium.onnx
curl -L -o "$PREFIX/piper/pt_BR-faber-medium.onnx.json" \
  https://huggingface.co/rhasspy/piper-voices/resolve/main/pt/pt_BR/faber/medium/pt_BR-faber-medium.onnx.json
```

Somas de conferência (sha256) dos arquivos usados neste notebook em 2026-12-10:

```text
7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5  kokoro/kokoro-v1.0.onnx
bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d  kokoro/voices-v1.0.bin
f6f4407b41e05e277e7f5cfd9b9ae957b1dfe763c6076a934734c0b448e09b31  vad/silero_vad.onnx
75e913eb463db0b6ac7ddf68d3e4c9ac19ace36dc3b710a81039b448352b8ffc  piper/pt_BR-faber-medium.onnx
```

Atenção: um venv guarda o caminho absoluto onde foi criado nos scripts de `bin/`. Se a pasta de
instalação for renomeada ou movida (aconteceu quando o projeto foi renomeado), o `edge-tts`
deixa de executar e a voz cai para o Kokoro (`edge falhou ... No such file`). Conserto: recriar o venv, ou
trocar o caminho antigo pelo novo nos arquivos de `<venv>/bin` e em `pyvenv.cfg`.

As versões dos pacotes acima são as que funcionam neste notebook. Os endereços dos modelos
respondiam (HTTP 200) em 2026-12-10. Se uma soma não bater, o arquivo mudou na origem: confira
antes de usar.

## 5. Configuração

Copie `share/config.example.toml` para `~/.config/omarchy-brain-voice/config.toml` e ajuste. Tudo do
motor fica na seção `[claude]`: `memory` (liga/desliga o ai-memory), `memory_project`, `vault`
(caminho do segundo cérebro), `skills` (lista de skills que o agente carrega), `tts` e vozes.
`memory_workspace` e `memory_project` precisam bater com o nome exato (diferencia maiúsculas) mostrado por
`ai-memory list-projects`; se o projeto não existir, o agente não consegue consultar a memória.

Resumo dos campos principais:

- `engine = "claude"`
- `[claude]`: `provider = "claude-code"`, `model = "claude-haiku-5-5"`, `tts = "edge"`,
  `voice = "pf_dora"` (reserva Kokoro), `speed`, `silence`, `idle_minutes`.
- Não é preciso chave de API nenhuma com este motor.

Modo de sessão (`session_mode`: `off`, `interview`, `meet` ou `training`) e a maioria dos campos acima
também mudam pelo painel de configuração (`Super+Alt+V`) ou por `omarchy-brain-voice settings set <chave> <valor>`.

Depois de mudar o arquivo à mão: `systemctl --user restart omarchy-brain-voice`.

## 6. Skills e regras pessoais

O agente de voz carrega só as skills listadas em `[claude].skills` (padrão: dez), por um plugin de links
(`~/.local/share/omarchy-brain-voice/skills-plugin`, criado pelo `install.sh`):
`study-brain`, `project-brain`, `idea-brain`, `article-brain`, `form-brain`, mais as de desenvolvimento
`cli-for-agents`, `verify-with-evidence`, `rigorous-review`, `agent-compatibility` e `state-machine`
(o plugin se chama `brain-skills`, então o agente as chama como `brain-skills:study-brain`).
A `form-brain` preenche formulários no navegador (por exemplo, candidatura de vaga) usando o
currículo e o perfil privados em `projects/career/` do cofre, e só envia depois
de revisão e confirmação explícita.
Elas e o `~/.claude/CLAUDE.md` precisam existir no notebook novo ANTES do `./install.sh`;
sem elas o instalador avisa e a voz fica sem a skill. Regra de pesquisa atual: só a
pesquisa do próprio agente (WebSearch/WebFetch), nunca janela de navegador.

## 7. Passo a passo no notebook novo

Atalho: `tools/bootstrap-claude-engine.sh --personal <pasta pessoal>` faz os passos 3 (skills e
`CLAUDE.md`), 4 (vozes e modelos, com conferência de sha256) e 5 (configuração inicial) abaixo.
Use `--dry-run` para só ver o que ele faria. Ele nunca sobrescreve nada que já exista.
A pasta pessoal é um repositório PRIVADO à parte (skills, `CLAUDE.md` e configuração), porque
o verificador de publicação deste repositório barra caminho e e-mail pessoais.


1. Instalar os requisitos da seção 3 e entrar no Claude Code com o login do plano.
2. Clonar o repositório e entrar na branch `claude-engine`.
3. Restaurar o cofre `~/vault/secondbrain`, o ai-memory e as skills/`CLAUDE.md` (seção 6).
4. Montar vozes e modelos (seção 4) e conferir as somas.
5. Criar o `config.toml` (seção 5).
6. Rodar `./install.sh` respondendo `y` às vozes (se faltarem), aos painéis, ao serviço e ao atalho e `n` aos extras
   (widget da barra e comandos `omarchy brain-voice` em `/usr/bin`, que pedem sudo). Depois `omarchy-restart-shell` (a barra pisca).
7. `systemctl --user start omarchy-brain-voice`, depois `omarchy-brain-voice doctor`.
8. Testar sem microfone: `omarchy-brain-voice listen say "pesquisa o que é Cilium em duas frases"`.
   Nenhuma janela de navegador deve abrir. Depois testar falando, com `Super+Shift+V`.

## 8. Limites conhecidos

- O `bootstrap` foi testado só em `--dry-run` e nos passos de modelo, soma, configuração e skills, em um `HOME` temporário; a criação dos ambientes Python não foi exercitada.
- O remoto do projeto original está como `upstream` (`wombatoperator/omarchy-voice`). O `origin` aponta para `menechini-ai/omarchy-brain-voice` (repositório ainda não criado no GitHub).
