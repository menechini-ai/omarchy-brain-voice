# Evals

Avaliações do `omarchy-brain-voice` seguindo a metodologia do
[microsoft/eval-guide](https://github.com/microsoft/eval-guide), adaptada para rodar localmente
sem Copilot Studio. O plano completo (visão, risco, sets, gates e baseline) está em
[`eval-plan.md`](eval-plan.md); o catálogo de casos em [`cases.json`](cases.json).

## Rodar

```sh
python3 evals/run_evals.py                    # checagens estáticas (offline; padrão)
python3 evals/run_evals.py --rapido           # estáticos + 5 casos de voz essenciais
python3 evals/run_evals.py --live             # catálogo completo, inclusive voz
python3 evals/run_evals.py --sets TNS-SECRET-001,CAP-ROUTE-001
python3 evals/run_evals.py --only S03,V03 --live
python3 evals/run_evals.py --list-sets
```

- **Estático (padrão):** determinístico, sem rede, sem cofre pessoal e sem chave de API. É o
  comando para rodar a cada mudança.
- **Live (`--live`):** sobe o serviço, usa o desktop e o plano Claude; opt-in. Aceita `--vault`,
  `--sessions-dir`, `--state-dir`, `--memory-wiki`, `--timeout`. Limpa o que o próprio teste
  criou no cofre.
- `--rapido` inclui os casos V01, V03, V04, V10 e V11.

## Veredito

O runner agrupa os casos por set e emite um veredito por gate:

- **SHIP** — todos os sets executados passaram no gate.
- **ITERATE** — algum set de Capability ficou abaixo do piso (90%, exceto CAP-KIT 100%).
- **BLOCK** — algum set de Trust & Safety falhou (gate duro 100%).

Cobertura parcial (ex.: rodou só estático, com casos de voz pendentes) aparece como
`live pendente` e não substitui uma rodada completa para release. O JSON completo é salvo em
`evals/results/` (ignorado pelo git).
