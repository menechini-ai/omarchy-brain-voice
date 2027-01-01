---
name: state-machine
description: >-
  Use when modelar ou revisar máquina de estados, transições, locks e concorrência em sessão, daemon ou tarefas: invariantes, deadlock, corrida e recuperação. Not for study-brain ou project-brain.
metadata:
  author: omarchy-brain-voice
  tags: [concurrency, state, dev]
---

# Máquina de estados e concorrência

Ideia adaptada da skill `statechart` do pstack (cursor/plugins), reescrita como versão leve para o `omarchy-brain-voice`, sem depender de Node, TLA+ ou Lean no dia a dia.

O daemon tem estado compartilhado entre threads e comandos (`sessao.py`, `session.py`, `claude_engine.py`, `tasks.py`). Modelar estados, eventos e invariantes antes de mexer mostra deadlock, corrida e estado órfão que teste feliz nenhum pega.

## Purpose

Extrair do código real a máquina de estados de uma parte do sistema (sessão, daemon, turno, tarefa, confirmação), listar invariantes, caçar transições perigosas e provar com teste concreto (ou, opcionalmente, modelo formal) antes de mudar.

## Quando usar

- Nova transição de estado ou nova ação de controle (`listen toggle|stop|confirm|cancel|keep|end|ask|answer`, `settings restart`, `task cancel|resume`).
- Bug intermitente ou travamento em sessão, resumo parcial, recuperação de sessão órfã, fila de confirmação, worker de tarefa.
- Alteração em lock/thread (`_LOCK` em `sessao.py`), socket de controle (`session.py`), estado do daemon, persistência (`sessao.json`, sidecars em `sessoes/`).

## Passos

1. **Extrair a máquina real do código.** Liste estados, eventos e efeitos a partir das funções e campos existentes (ex.: sessão aberta/encerrada, modo Normal/Reunião/Entrevista/Treino, aviso de inatividade pendente, resumo parcial pendente/em voo/falhou, confirmação pendente em `listen confirm|cancel`, tarefa queued/running/blocked/finished/cancelled, worker systemd ativo/inativo). Leia o código; não invente nomes de estado que não existem.
2. **Tabela de transições.** Monte:

   | Estado | Evento | Guarda | Próximo | Efeitos | Quem chama |
   | --- | --- | --- | --- | --- | --- |

   Quem chama inclui: thread do turno, socket de controle, botão do painel QML, sumarização em background, recuperação no start, timer de inatividade, `install.sh`/systemd.
3. **Invariantes explícitos.** Escreva as regras que precisam valer em todo estado alcançável, por exemplo:
   - uma passada só regrava a nota/estado de sessão por vez (o lock serializa leitura-mudança-escrita);
   - nenhum lock fica segurado durante subprocesso, chamada ao modelo, rede ou I/O lento;
   - depois de encerrar, não volta a ouvir/transcrever aquela sessão e a nota final não é sobrescrita por resumo parcial atrasado;
   - resumo parcial em voo não vira final duplicado; falha do parcial não perde o que já foi coletado;
   - `keep`/`end` repetidos são idempotentes; `cancel` da confirmação não executa a ação pendente;
   - sessão órfã é fechada uma única vez (sem duplicar nota) mesmo com dois arranques;
   - em Reunião/Entrevista o turno continua sem ferramentas de desktop, escrita, skill ou web;
   - tarefa cancelada encerra o worker e não deixa processo órfão; `request_key` repetida não cria segunda tarefa.
4. **Caçar defeitos.** Para cada invariante, tente o cenário que quebra: check-then-act fora do lock; dois eventos simultâneos (resumo parcial + `end`; `toggle` + botão do painel; `cancel` + confirmação); bloqueio de thread com lock segurado; lock adquirido em ordem diferente; perda de evento por fila sem limite; estado recuperado de arquivo pela metade; relógio/timeout e processo que cai no meio; reentrância de `RLock` mascarando escrita fora de ordem.
5. **Provar com teste concreto.** Prefira teste determinístico em `tests/`:
   - threads com `threading.Barrier`/`Event`, timeout curto e asserção de estado final;
   - mocks de modelo/subprocesso/rede/relógio (suíte offline, sem desktop nem mic);
   - casos de crash/recovery usando diretório temporário e sidecars;
   - rode `python -m unittest tests.test_sessao -v` (ou o módulo da área) antes e depois da correção.
6. **Modelo formal (opcional, só se o dono pedir).** Para prova matemática de ausência de deadlock/corrida, modele em TLA+ (TLC) ou Lean 4 em uma pasta temporária **fora** do repositório, sem commitar toolchain, `.lake/` nem artefatos; copie o pacote antes se a ferramenta escrever no diretório. Isso não é pré-requisito para o trabalho normal e nada do repo pode depender dele.

## Diagrama de saída

Use Mermaid `stateDiagram-v2` com os nomes reais dos estados (ou tabela se ficar grande):

```mermaid
stateDiagram-v2
  [*] --> Fechada
  Fechada --> Aberta: iniciar(modo)
  Aberta --> Aberta: ouvir / registrar
  Aberta --> Encerrando: encerrar / inatividade
  Encerrando --> Fechada: nota gravada
```

Confirme cada nome e cada seta no código antes de mostrar; o diagrama é hipótese até bater com as funções e testes.

## Formato do relatório

- **Máquina:** diagrama/tabela e arquivo(s) fonte de cada estado.
- **Invariantes:** lista do que precisa valer.
- **Riscos:** severidade, arquivo:linha, cenário e correção sugerida (sem editar se o pedido era só modelar).
- **Prova:** teste(s) adicionado(s)/rodado(s) e saída curta; se só modelou, diga que nada foi alterado.

## Guardrails

- Não remova nem afrouxe lock, serialização, sandbox, policy gate ou confirmação para "destravar" um teste; o `AGENTS.md` manda consertar o ambiente do teste, não o controle de produção.
- Não troque um lock por `sleep`, timeout maior ou retry cego.
- Mudança de estado precisa de teste de comportamento e, se tocar sessão/modo, cobertura em `tests/test_sessao.py`; se tocar política/segurança, nos testes correspondentes.
- Preserve o que já foi gravado em falha no meio (estado parcial + sidecar) em vez de recomeçar do zero.
