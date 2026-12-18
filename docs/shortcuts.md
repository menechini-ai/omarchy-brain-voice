# Local voice shortcuts

Some commands do not need a model. "Abre o terminal" is one `omarchy launch terminal`, so a
short exact phrase can run it directly: no Claude turn, no wait for the model, nothing spent from
your plan. Anything that is not a shortcut goes to Claude as before.

Shortcuts are **off by default**. Turn them on in `~/.config/omarchy-brain-voice/config.toml`
(or edit the example) and restart the daemon:

```toml
[intents]
enabled = true
speak = true      # false: a desktop notification only, no voice
```

## Built-in phrases

| Say | Runs |
|---|---|
| abre o terminal / abre um terminal novo | `omarchy launch terminal` |
| abre o navegador (browser, chrome) | `omarchy launch browser` |
| abre os arquivos / o gerenciador de arquivos | `omarchy launch files` |
| fecha a janela (a janela atual, essa janela) | `hl.dsp.window.close()` |
| próxima janela / janela anterior | `hl.dsp.window.cycle_next()` |
| coloca (a janela) em tela cheia / tela cheia | `hl.dsp.window.fullscreen({ mode = "fullscreen" })` |
| maximiza (a janela) | `hl.dsp.window.fullscreen({ mode = "maximized" })` |
| deixa a janela flutuante | `hl.dsp.window.float({ action = "toggle" })` |
| vai para a área de trabalho 3 (workspace, espaço; números 1 a 9, também por extenso) | focus workspace N |
| próxima área de trabalho / área de trabalho anterior | focus workspace `m+1` / `m-1` |
| abre / mostra / alterna o scratchpad | `hl.dsp.workspace.toggle_special("scratchpad")` |
| tranca a tela / bloqueia o computador | `omarchy system lock` |
| tira um print / captura a tela (inteira) | `omarchy capture screenshot fullscreen save` |
| aumenta / abaixa o volume (o som) | `omarchy audio output volume raise` / `lower` |
| muta / silencia o volume (o som, o áudio) | `omarchy audio output volume mute-toggle` |
| aumenta / diminui o brilho | `omarchy brightness display +10%` / `10%-` |

Accents, punctuation, a leading "Oma", "por favor", "pode" and similar are ignored. The match is
on the **whole phrase**: "abre o terminal e apaga tudo", "como eu abro o terminal" and "fecha a
janela do navegador" are not shortcuts and go to the model.

Muting the microphone is deliberately not a shortcut: the daemon listens through it, so a mute
by voice could not be undone by voice.

## Your own phrases

```toml
[[intents.custom]]
say = ["abre o spotify", "toca música"]
tool = "omarchy_cli"
args = { command = "launch spotify" }
reply = "Abrindo o Spotify."
```

Your phrases win over the built-in ones. Only `launch_app`, `omarchy_cli` and `hypr_dispatch` are
allowed as tools: no shell, typing, clipboard or tasks, because a misheard phrase must not reach
anything that can do damage. A bad entry, or a phrase already used by an earlier custom entry, is
ignored and reported by `omarchy-brain-voice doctor`.

## What does not change

- A shortcut runs through the same policy gate as every model tool call: deny rules still refuse,
  confirm rules still ask for "confirma" or "cancela".
- Shortcuts are never used during a Meet, Interview or Training session or a lesson, where nothing
  should run from a heard phrase.
- Every run is written to `session.log` as `intent  <name> -> <tool> ...`
  (`omarchy-brain-voice log -f`).

## Checking

```sh
omarchy-brain-voice intents                      # all shortcuts and whether they are on
omarchy-brain-voice intents test "abre o terminal"   # what a phrase would run (nothing is executed)
```

The code is in `src/omarchy_brain_voice/intents.py`; the hook is `_try_intent` in `claude_engine.py`.
