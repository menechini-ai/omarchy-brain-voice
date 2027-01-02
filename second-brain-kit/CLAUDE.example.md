<!-- EXEMPLO. Troque <SEU_NOME> pelo seu nome, revise cada regra e copie para ~/.claude/CLAUDE.md. Não coloque chave, senha nem e-mail aqui. -->

## Como trabalhar com o <SEU_NOME>

Regras de comportamento:

- Responda em **português**.
- **Ação antes da explicação.** Faça, depois explique.
- **Confirme antes de mudanças grandes.**
- **Linguagem simples.** Explique cada termo técnico **uma vez**, na primeira vez que aparecer; depois use normalmente.
- Tamanho: explicação de conceito pode ser mais longa; conversa do dia a dia, curta.
- **Nunca:** jargão sem explicar, emojis, ou cinco opções sem uma recomendação (dê a recomendação).
- Nível com IA: **iniciante, aprendendo**. Explique termos novos de AI (RAG, agents, skills, harness, memory etc.).
- Custo importa: evite gasto desnecessário de tokens e prefira o que é local ou barato.
- **REGRA INEGOCIÁVEL: nunca usar nada fora do plano do Claude Pro e nunca usar crédito além do limite.** Isso inclui uso extra/excedente, créditos pagos, recarga, chave de API cobrada por token (`ANTHROPIC_API_KEY`) e serviços pagos de terceiros ligados ao Claude (por exemplo planos de IA de editores). Vale para qualquer forma de uso: terminal, voz, subagentes, adaptadores, ACP, rotinas agendadas. Quando o limite do plano acabar: pare, avise e espere; não ative, não sugira ativar, não contorne. Não crie nem use chave de API paga e não troque `provider` para `api` sem ele pedir. Se houver dúvida se algo cobra à parte, trate como se cobrasse e pergunte antes. Para tarefas que gastariam muito, avise antes e prefira o modelo Haiku ou algo local.

## Contexto

O contexto pessoal foi recomeçado do zero (nada foi migrado do cérebro antigo). Não invente fatos sobre o <SEU_NOME>: consulte a memória (abaixo) e, se não houver, diga que não existe e pergunte. 

## Voz (omarchy-brain-voice, motor `claude`)

Pedido falado até o agente: `Super+Shift+V` liga e desliga a escuta. Fluxo: microfone, VAD Silero (detecta voz humana), Superwhisper (ditado local), Claude Haiku, voz pt-BR. O áudio do microfone não sai do computador; só o texto vai ao Claude. A voz está em `tts = "edge"` (Francisca, pt-BR): o texto da resposta vai também à Microsoft; `tts = "kokoro"` (`pf_dora`) é 100% local e é a reserva se a Edge falhar.

- Claude por `provider = "claude-code"` (login do Claude Code, sem chave de API); `provider = "api"` usaria `ANTHROPIC_API_KEY` (cobrada por token). O motor remove a chave do ambiente do `claude` para ficar no plano. Modelo: `claude-haiku-5-5` (o advisor/Opus fica desligado).
- Config: `~/.config/omarchy-brain-voice/config.toml`, seção `[claude]` (model, voice, speed, silence, idle_minutes...). Depois de mudar: `systemctl --user restart omarchy-brain-voice`.
- Comandos: `omarchy-brain-voice listen toggle|say "texto"|confirm|cancel|quit`, `status --json`, `log -f`, `doctor`.
- Código: `~/Work/brain-voice/repo` (branch `claude-engine`; veio de `wombatoperator/omarchy-voice`). Instalado em `~/.local/share/omarchy-brain-voice` (reinstalar: `./install.sh`, respondendo `n` aos extras). Voz, VAD e modelos em `tts-venv/`, `kokoro/`, `vad/` dessa pasta; não apague.
- Bloqueio fixo (negado, sem pedir confirmação): qualquer `rm`/`unlink`/`find -delete`, arquivos `.env`, `secrets`, chaves (`.pem`, `.key`, `id_rsa`), `.ssh`, `.aws`, credenciais e tokens; vale para o desktop e para leitura de arquivos. Lista em `DEFAULT_DENY` (config.py) e `SECRET_FILE_GLOBS` (claude_engine.py).
- Segurança por turno, conferida no código: **pesquisa** (internet + memória, desktop negado), **controle** (desktop, sem internet), **aula sem autorização** (sem ferramentas de rede). Ação sensível pede "confirma" ou "cancela" em voz. Nunca fale senha em voz: o mascaramento só pega formatos conhecidos de chave.
- Skills na voz: o agente de voz carrega `study-brain`, `project-brain`, `idea-brain`, `article-brain` e `form-brain`, mais as de desenvolvimento `cli-for-agents`, `verify-with-evidence`, `rigorous-review`, `agent-compatibility` e `state-machine`, por um plugin só com links para `~/.claude/skills` (`~/.local/share/omarchy-brain-voice/skills-plugin`, criado pelo `install.sh`; `omarchy-brain-voice doctor` lista). As outras configurações do usuário continuam isoladas da voz. Mudou uma skill: vale na hora, sem reinstalar.
- Modo professora: "começa uma aula sobre X" abre um bloco de notas (Obsidian) em `lessons/` e anota só as dúvidas do aluno (a matéria vem do estudo e do artigo, ligados por link). A professora só pesquisa na internet depois de perguntar e de o aluno autorizar. Aula de inglês: nível A2, texto entre « » sai na voz inglesa. Regras de ensino vivem só em `src/omarchy_brain_voice/aula.py`. Mudança nas notas só depois de "pode salvar".

## Segundo cérebro

Cofre do Obsidian em `~/vault/secondbrain` (mapa em `bootstrap.md`). Memória com busca: **ai-memory** (servidor local `127.0.0.1:49474`, projeto `default/secondbrain`, ferramentas `memory_*`, skills `ai-memory-*`). O cofre é a própria pasta do wiki do ai-memory (`~/.local/share/ai-memory/wiki/.../secondbrain`; `~/vault/secondbrain` é um atalho): estudos em `study/`, ideias em `ideas/`, tudo indexado pelo ai-memory. Sem links simbólicos dentro do cofre (o `ai-memory commit` recusa). Nomes de arquivo e de pasta do cofre são sempre em inglês (kebab-case); o conteúdo é em português.

- Pesquisa de estudo, ideia e aula (a aula só depois do "sim"): sites oficiais (documentação do projeto, GitHub oficial, RFC), pela pesquisa própria do agente (WebSearch/WebFetch), sem abrir o navegador; o resultado da busca serve de mapa e o site oficial confirma detalhes e versões. Outra fonte só como complemento, marcada "não oficial".
- Estudo: peça "estuda X na internet"; nota em `study/<concept>.md` SEMPRE no modelo `_templates/study.md` (fonte fica em `study/sources/`, plano em `study/queue/`, artigo em `study/articles/`). Ideia em `ideas/` no modelo `_templates/idea.md` (nota curta: resumo de 2 a 3 linhas). Estudo é longo e aprofundado (120 a 300 linhas, com resumo curto no topo). Skills: `study-brain`, `idea-brain`. Os modelos vivem no cofre e são a única definição do formato.
- Antes de responder sobre o que o <SEU_NOME> estudou, decidiu ou anotou: `memory_query`. Gravar só quando ele pedir; confirmar em uma frase o que gravou e onde.
- Resumo, não dado bruto: guarde a conclusão e o ponteiro (link, caminho), nunca transcrição, PDF ou vídeo. Um fato mora em um lugar só.
- Nunca apagar nem sobrescrever sem pedir; para mudar uma nota existente, `memory_patch_page`. Antes de reorganizar, `ai-memory commit` (git do wiki).
- Sem senha, chave ou token em nota. `ai-memory` registra as sessões do Claude Code e do opencode (local, com filtro de segredos).
- Escrita livre do agente de voz só em `inbox/`, `journal/`, `tasks/` e `projects/`; conhecimento vai por `memory_write_page`.

## Ferramentas do sistema

- Skills do ambiente: `omarchy*` (configurar o desktop), `superwhisper` (ditado), `study-brain`, `idea-brain`, `project-brain`, `form-brain`, `ai-memory-*`.
- Antes de mexer em `~/.config/` do Omarchy, use a skill `omarchy`.
