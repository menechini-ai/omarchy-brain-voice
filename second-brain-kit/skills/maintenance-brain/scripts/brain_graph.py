#!/usr/bin/env python3
"""Grafo e confiança do cofre (SOMENTE LEITURA).

Uso:
  brain_graph.py graph     [--vault DIR]              hubs, órfãs, links sem destino, nomes repetidos
  brain_graph.py header [--vault DIR] [--changed]  cabeçalho duplo, aspas faltando, <...> sobrando
  brain_graph.py confidence [--vault DIR] [--top 15]   notas por nível de confiança ([?], testado, fontes)
  brain_graph.py metrics  [--vault DIR]              números para comparar mês a mês (órfãs, links por nota, palavras)

Conceitos adaptados do Graphify (github.com/Graphify-Labs/graphify, só as ideias; nada foi instalado):
nós centrais (hubs), nós isolados, ligações sem destino, e marcação do que é certo x deduzido ([?]).
Só lê arquivos .md (e usa `git` para --changed); nunca escreve, move nem apaga. Sem internet, sem dependências.
"""
from __future__ import annotations

import argparse
import collections
import datetime
import re
import subprocess
import sys
from pathlib import Path

PADRAO = Path.home() / "vault" / "secondbrain"
LINK = re.compile(r"\[\[([^\]|#]+)")
PLACEHOLDER = re.compile(r"<[^<>\n`]{3,}>")
DUVIDA = "[?]"
# Notas que não precisam de link de entrada (índices, registros e modelos)
SEM_ENTRADA_OK = ("_templates/", "_meta", "bootstrap", "log-", "_rules/", "_lint/", "README", "/00-", "journal/",
                  "tasks/", "inbox/")


def notas(raiz: Path) -> dict[str, Path]:
    saida = {}
    for p in raiz.rglob("*.md"):
        if ".git" in p.parts:
            continue
        saida[str(p.relative_to(raiz))[:-3]] = p
    return saida


def sem_codigo(texto: str) -> str:
    texto = re.sub(r"```.*?```", "", texto, flags=re.S)
    texto = re.sub(r"<!--.*?-->", "", texto, flags=re.S)
    return re.sub(r"`[^`\n]*`", "", texto)


def construir(raiz: Path):
    files = notas(raiz)
    extras = {str(p.relative_to(raiz)) for ext in ("base", "canvas") for p in raiz.rglob("*." + ext) if ".git" not in p.parts}
    stems = collections.defaultdict(list)
    for k in files:
        stems[k.rsplit("/", 1)[-1]].append(k)
    entrada, saida, quebrados, ambiguos = collections.Counter(), collections.Counter(), [], []
    for k, p in files.items():
        if k.startswith("_templates/"):
            continue
        for l in set(LINK.findall(sem_codigo(p.read_text(encoding="utf-8", errors="replace")))):
            l = l.strip()
            if l in extras:
                continue
            if l in files:
                alvo = l
            elif len(stems.get(l, [])) == 1:
                alvo = stems[l][0]
            elif len(stems.get(l, [])) > 1:
                ambiguos.append((k, l))
                continue
            else:
                quebrados.append((k, l))
                continue
            if alvo != k:
                entrada[alvo] += 1
                saida[k] += 1
    return files, stems, entrada, saida, quebrados, ambiguos


def duvidas(p: Path) -> int:
    return p.read_text(encoding="utf-8", errors="replace").count(DUVIDA)


def cmd_graph(raiz: Path) -> int:
    files, stems, entrada, saida, quebrados, ambiguos = construir(raiz)
    conta = [k for k in files if not k.startswith("_templates/")]
    pastas = collections.Counter(k.split("/")[0] if "/" in k else "(raiz)" for k in conta)
    print(f"Notas: {len(conta)} | " + ", ".join(f"{a} {b}" for a, b in pastas.most_common()))
    print("Hubs (mais links de entrada):",
          "; ".join(f"{k.rsplit('/', 1)[-1]} {n}" for k, n in entrada.most_common(8)))
    orfas = [k for k in conta if entrada[k] == 0 and not any(s in k for s in SEM_ENTRADA_OK)]
    aulas = [k for k in orfas if k.startswith("lessons/")]
    outras = [k for k in orfas if not k.startswith("lessons/")]
    print(f"Sem link de entrada: {len(orfas)} (aulas {len(aulas)}): " + (", ".join(outras[:12]) or "nenhuma fora das aulas"))
    sem_saida = [k for k in conta if saida[k] == 0 and not any(s in k for s in SEM_ENTRADA_OK)]
    print(f"Sem link de saída ({len(sem_saida)}): " + (", ".join(sem_saida[:10]) or "nenhuma"))
    print(f"Links sem destino ({len(quebrados)}): " + ("; ".join(f"{a.rsplit('/', 1)[-1]} -> [[{b}]]" for a, b in quebrados[:10]) or "nenhum"))
    rep = {s: v for s, v in stems.items() if len(v) > 1 and s != "README" and not all(x.startswith("_templates/") for x in v)}
    print(f"Nomes repetidos ({len(rep)}): " + ("; ".join(f"{s}: {' | '.join(v)}" for s, v in list(rep.items())[:6]) or "nenhum"))
    print(f"Links ambíguos (só o nome, destino duplicado) ({len(ambiguos)}): " + ("; ".join(f"{a.rsplit('/', 1)[-1]} -> [[{b}]]" for a, b in ambiguos[:6]) or "nenhum"))
    risco = sorted(((entrada[k] * duvidas(files[k]), k) for k in conta if entrada[k] and duvidas(files[k]) >= 3), reverse=True)[:5]
    print("Hubs com muita dúvida ([?]), a conferir primeiro: " + ("; ".join(f"{k.rsplit('/', 1)[-1]} ({entrada[k]} entradas, {duvidas(files[k])} [?])" for _, k in risco) or "nenhum"))
    return 0


def cmd_metrics(raiz: Path) -> int:
    """Números de saúde do cofre. A tendência importa mais que o valor: taxa de órfãs subindo = estudo sem ligar."""
    files, _, entrada, saida, quebrados, _ = construir(raiz)
    conta = [k for k in files if not k.startswith("_templates/")]
    palavras = sum(len(files[k].read_text(encoding="utf-8", errors="replace").split()) for k in conta)
    links = sum(saida[k] for k in conta)
    base = [k for k in conta if not any(x in k for x in SEM_ENTRADA_OK) and not k.startswith("lessons/")]
    orfas = [k for k in base if entrada[k] == 0]
    print(f"Data: {datetime.date.today()}  |  cofre: {raiz}")
    print(f"Notas: {len(conta)}  |  palavras: {palavras:,}  |  links entre notas: {links}")
    print(f"Links por nota: {links / len(conta):.2f}" if conta else "Links por nota: 0")
    taxa = 100 * len(orfas) / len(base) if base else 0.0
    print(f"Órfãs (sem link de entrada; sem aulas, diário, tarefas, inbox, índices): {len(orfas)} de {len(base)} = {taxa:.1f}%")
    print(f"Links sem destino: {len(quebrados)}")
    print("Mais ligadas: " + "; ".join(f"{k.rsplit('/', 1)[-1]} {n}" for k, n in entrada.most_common(10)))
    print("\nSó leitura. Anote estes números no relatório mensal e compare com o mês anterior.")
    return 0


def header_blocks(texto: str) -> list[str]:
    blocos, corpo = [], texto
    while True:
        m = re.match(r"^\s*---\s*\n(.*?)\n---\s*\n?", corpo, re.S)
        if not m:
            break
        blocos.append(m.group(1))
        corpo = corpo[m.end():]
    return blocos


def alterados(raiz: Path) -> set[str] | None:
    try:
        a = subprocess.run(["git", "-C", str(raiz), "status", "--porcelain"], capture_output=True, text=True, timeout=20)
        b = subprocess.run(["git", "-C", str(raiz), "diff", "--name-only", "HEAD~1", "HEAD"], capture_output=True, text=True, timeout=20)
    except Exception:
        return None
    if a.returncode != 0:
        return None
    nomes = {l[3:].strip().strip('"') for l in a.stdout.splitlines() if len(l) > 3}
    nomes |= {l.strip() for l in b.stdout.splitlines()}
    return {n[:-3] for n in nomes if n.endswith(".md")}


def cmd_header(raiz: Path, so_alterados: bool) -> int:
    files = notas(raiz)
    alvo = alterados(raiz) if so_alterados else None
    if so_alterados and alvo is None:
        print("aviso: git indisponível; verificando tudo")
    problemas, total = [], 0
    for k, p in sorted(files.items()):
        if k.startswith("_templates/") or (alvo is not None and k not in alvo):
            continue
        total += 1
        texto = p.read_text(encoding="utf-8", errors="replace")
        blocos = header_blocks(texto)
        if not blocos:
            if not k.endswith(("README", "log-2026-12")) and "/log-" not in k:
                problemas.append(f"{k}: sem cabeçalho")
            continue
        if len(blocos) > 1:
            problemas.append(f"{k}: cabeçalho duplo ({len(blocos)} blocos)")
        for bloco in blocos:
            for linha in bloco.splitlines():
                m = re.match(r"^(title|titulo|abstract|tema|publico):\s+(.*)$", linha)
                if m:
                    v = m.group(2).strip()
                    if v and v[0] not in "\"'[{|>" and ": " in v:
                        problemas.append(f"{k}: `{m.group(1)}` com dois-pontos sem aspas (o ai-memory recusa)")
                        break
        if PLACEHOLDER.search(sem_codigo(texto)):
            problemas.append(f"{k}: sobrou campo <...> sem preencher")
    print(f"Cabeçalhos verificados: {total}" + (" (só os alterados)" if alvo is not None else ""))
    for p in problemas[:30]:
        print(" -", p)
    print("Tudo certo." if not problemas else f"{len(problemas)} problema(s).")
    return 0


def cmd_confidence(raiz: Path, top: int) -> int:
    linhas = []
    for k, p in notas(raiz).items():
        if not k.startswith(("study/", "projects/")) or "/queue/" in k or "/sources/" in k:
            continue
        texto = p.read_text(encoding="utf-8", errors="replace")
        bloco = "\n".join(header_blocks(texto))
        conf = (re.search(r"^confidence:\s*(\w+)", bloco, re.M) or [None, "-"])[1]
        testado = (re.search(r"^testado:\s*(\w+)", bloco, re.M) or [None, "-"])[1]
        datas = re.findall(r"acesso:\s*[\"']?(\d{4}-\d{2}-\d{2})", bloco)
        linhas.append((texto.count(DUVIDA), k, conf, testado, len(datas), min(datas) if datas else "-"))
    linhas.sort(reverse=True)
    total = sum(l[0] for l in linhas)
    print(f"Notas de estudo e projeto: {len(linhas)} | total de [?]: {total} | testado=false: {sum(1 for l in linhas if l[3] == 'false')}")
    print(f"{'[?]':>4}  {'confiança':<9} {'testado':<7} {'fontes':<6} {'acesso mais antigo':<18} nota")
    for d, k, c, t, nf, ant in linhas[:top]:
        print(f"{d:>4}  {c:<9} {t:<7} {nf:<6} {ant:<18} {k}")
    sem = [l[1] for l in linhas if l[4] == 0 and l[2] != "-"]
    if sem:
        print("Sem nenhuma fonte com data de acesso:", ", ".join(sem[:8]))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("modo", choices=["graph", "header", "confidence", "metrics"])
    ap.add_argument("--vault", default=str(PADRAO))
    ap.add_argument("--changed", action="store_true", help="header: só notas alteradas (git)")
    ap.add_argument("--top", type=int, default=15)
    a = ap.parse_args()
    raiz = Path(a.vault).expanduser().resolve()
    if not raiz.is_dir():
        print(f"cofre não encontrado: {raiz}")
        return 2
    if a.modo == "graph":
        return cmd_graph(raiz)
    if a.modo == "metrics":
        return cmd_metrics(raiz)
    if a.modo == "header":
        return cmd_header(raiz, a.changed)
    return cmd_confidence(raiz, a.top)


if __name__ == "__main__":
    sys.exit(main())
