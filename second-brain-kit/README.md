# second-brain-kit (dentro do omarchy-brain-voice)

Skills do Claude Code, modelos de notas (Obsidian) e arquivos de exemplo para montar um
"segundo cérebro" por voz e por texto. Esta pasta faz parte do repositório **omarchy-brain-voice** (a voz) e funciona junto com o **ai-memory** (a memória com busca). Este kit não tem dado pessoal.

## O que tem aqui

| Pasta ou arquivo | Para quê | Vai para |
|---|---|---|
| `skills/` | `study-brain`, `idea-brain`, `project-brain`, `article-brain`, `form-brain`, `maintenance-brain`, `review-brain` | `~/.claude/skills/` |
| `vault-templates/` | Modelos das notas (estudo, ideia, projeto, artigo, decisão, reunião, entrevista...) | `~/vault/secondbrain/_templates/` |
| `CLAUDE.example.md` | Regras de comportamento do agente, com `<SEU_NOME>` | `~/.claude/CLAUDE.md` (depois de editar) |
| `config.example.toml` | Configuração da voz | `~/.config/omarchy-brain-voice/config.toml` |

## Instalação em três passos

1. Clone o repositório:

       git clone https://github.com/menechini-ai/omarchy-brain-voice.git

2. Rode o bootstrap (baixa vozes e modelos e copia skills e modelos sem sobrescrever nada):

       cd omarchy-brain-voice
       tools/bootstrap-claude-engine.sh --personal second-brain-kit

3. Instale a voz:

       ./install.sh

Depois edite `~/.claude/CLAUDE.md` (troque `<SEU_NOME>`) e revise `~/.config/omarchy-brain-voice/config.toml`.
O bootstrap nunca sobrescreve um arquivo que já existe.

## Sua cópia privada

Não coloque seus dados neste repositório. Guarde o CLAUDE.md já preenchido e a config real
num repositório privado à parte (no meu caso, a pasta `personal/`).

## Antes de publicar

    python3 tools/check_public_files.py --staged    # na raiz do repositório
    python3 tools/check_public_files.py --history

Ela barra chave de API, token, caminho `/home/<usuario>`, e-mail pessoal e qualquer termo
da sua lista privada em `~/.config/brain-voice/deny-terms.txt` (um por linha, nunca publicada).
