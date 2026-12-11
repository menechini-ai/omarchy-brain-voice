#!/usr/bin/env python3
"""Checagem do cofre (SOMENTE LEITURA): notas parecidas e nota de qualidade.

Uso:
  brain_check.py dup      [--vault DIR] [--min 0.4]
  brain_check.py quality [--vault DIR] [--top 10]
  brain_check.py secrets  [--vault DIR]

`secrets` procura chave, token, senha e dados de acesso nas notas (e nos dados dos plugins do Obsidian).
Mostra só arquivo, linha e regra: NUNCA imprime o texto encontrado.

Só lê arquivos .md; nunca escreve, move nem apaga. Sem internet, sem dependências.
Ideia de duplicatas e de nota de qualidade adaptada de skill-kwonledge (projeto de terceiros).
"""
from __future__ import annotations

import argparse
import difflib
import os
import re
import sys
from pathlib import Path

PASTAS = ("study", "ideas")          # onde procurar; aulas ficam de fora (são registro de conversa)
IGNORAR = ("queue",)                    # planos de estudo não são conhecimento
STOP = set("para como mais isso essa esse uma uns umas dos das com que por não sim ser são está foi tem mas ou "
           "pelo pela entre sobre quando onde cada qual seu sua seus suas também muito pode podem então".split())
PLACEHOLDER = re.compile(r"<[^<>\n]{3,}>")
LINK = re.compile(r"\[\[([^\]|#]+)")


def ler_nota(path: Path, raiz: Path) -> dict:
    texto = path.read_text(encoding="utf-8", errors="replace")
    fm, corpo = {}, texto
    # O ai-memory grava o seu bloco de cabeçalho no topo e o bloco do modelo vem logo depois:
    # lê todos os blocos seguidos e junta os campos (o primeiro valor preenchido vence).
    while True:
        m = re.match(r"^\s*---\s*\n(.*?)\n---\s*\n?", corpo, re.S)
        if not m:
            break
        chave = None
        for linha in m.group(1).splitlines():
            if re.match(r"^[A-Za-z_]+:", linha):
                chave, _, val = linha.partition(":")
                val = val.split("  #")[0].strip()
                if not fm.get(chave):
                    fm[chave] = val
                else:
                    chave = None
            elif chave and linha.strip().startswith("- "):
                fm[chave] = (fm.get(chave, "") + "," + linha.strip()[2:]).strip(",")
        corpo = corpo[m.end():]
    titulo = fm.get("title") or next((l[2:].strip() for l in corpo.splitlines() if l.startswith("# ")), path.stem)
    tags = [t.strip().lower() for t in re.sub(r"[\[\]]", "", fm.get("tags", "")).split(",") if t.strip()]
    return {"path": path, "rel": str(path.relative_to(raiz)), "fm": fm, "corpo": corpo, "texto": texto,
            "titulo": titulo, "tags": tags, "kind": fm.get("kind", "")}


def carregar(raiz: Path) -> list[dict]:
    notas = []
    for pasta in PASTAS:
        base = raiz / "memory" / pasta if (raiz / "memory" / pasta).is_dir() else raiz / pasta
        if not base.is_dir():
            continue
        for dp, dn, fn in os.walk(base, followlinks=True):
            dn[:] = [d for d in dn if d not in IGNORAR]
            for f in sorted(fn):
                if f.endswith(".md") and not f.startswith("00-"):
                    notas.append(ler_nota(Path(dp) / f, raiz))
    return notas


def palavras(texto: str) -> set[str]:
    return {w for w in re.findall(r"[a-zà-ú0-9]{4,}", texto.lower()) if w not in STOP}


def jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a and b and (a | b) else 0.0


def cmd_dup(raiz: Path, minimo: float) -> int:
    notas = carregar(raiz)
    for n in notas:
        n["pal"] = palavras(n["corpo"])
    achados = []
    for i, a in enumerate(notas):
        for b in notas[i + 1:]:
            if a["kind"] != b["kind"]:           # estudo x artigo do mesmo tema é esperado, não duplicata
                continue
            t = difflib.SequenceMatcher(None, a["titulo"].lower(), b["titulo"].lower()).ratio()
            c = jaccard(a["pal"], b["pal"])
            g = jaccard(set(a["tags"]), set(b["tags"]))
            s = 0.4 * t + 0.4 * c + 0.2 * g
            if s >= minimo:
                achados.append((s, t, c, g, a["rel"], b["rel"]))
    print(f"Notas lidas: {len(notas)} ({', '.join(PASTAS)}). Limite: {minimo}")
    if not achados:
        print("Nenhum par parecido.")
        return 0
    for s, t, c, g, a, b in sorted(achados, reverse=True):
        nivel = "ALTA" if s >= 0.7 else "MÉDIA"
        print(f"{nivel} {s:.2f} (título {t:.2f}, texto {c:.2f}, tags {g:.2f})\n  {a}\n  {b}")
    print("\nSó leitura: nada foi alterado. Unir ou apagar só com o 'pode' do dono do cofre.")
    return 0


def note_quality(n: dict, existentes: set[str]) -> tuple[int, list[str]]:
    fm, corpo, probs = n["fm"], n["corpo"], []
    # Estrutura (35): campos do cabeçalho
    obrig = ["title", "created", "updated", "abstract", "tags"]
    if n["kind"] in ("concept", "article"):
        obrig += ["id", "confidence", "fontes"]
    faltam = [k for k in obrig if not fm.get(k) or fm.get(k) in ("[]",)]
    estrutura = round(35 * (1 - len(faltam) / len(obrig)))
    if faltam:
        probs.append("falta no cabeçalho: " + ", ".join(faltam))
    # Conteúdo (30): tamanho útil, corpo com substância
    linhas = len([l for l in corpo.splitlines() if l.strip()])
    alvo = {"concept": 60, "article": 100}.get(n["kind"], 8)
    conteudo = round(30 * min(1.0, linhas / alvo))
    if conteudo < 30:
        probs.append(f"curta: {linhas} linhas úteis (esperado ~{alvo})")
    # Completude (20): sem placeholders nem seções vazias
    sem_codigo = re.sub(r"`[^`\n]*`", "", re.sub(r"```.*?```", "", corpo, flags=re.S))
    ph = len(PLACEHOLDER.findall(sem_codigo)) + sem_codigo.count("…")
    secoes = re.split(r"^##+ .*$", corpo, flags=re.M)[1:]
    vazias = sum(1 for s in secoes if not s.strip())
    completude = max(0, 20 - 4 * ph - 4 * vazias)
    if ph:
        probs.append(f"{ph} campo(s) sem preencher")
    if vazias:
        probs.append(f"{vazias} seção(ões) vazia(s)")
    # Conexões (15): links para notas que existem
    links = {l.strip().removesuffix(".md") for l in LINK.findall(n["texto"])}
    validos = {l for l in links if l in existentes or l.split("/")[-1] in existentes}
    conexoes = 0
    if validos:
        conexoes += 10
    if n["tags"]:
        conexoes += 5
    if not validos:
        probs.append("sem link [[...]] para nota existente")
    if links - validos:
        probs.append("link quebrado: " + ", ".join(sorted(links - validos)[:3]))
    return estrutura + conteudo + completude + conexoes, probs


def cmd_quality(raiz: Path, top: int) -> int:
    notas = carregar(raiz)
    existentes = set()
    for dp, dn, fn in os.walk(raiz, followlinks=True):
        dn[:] = [d for d in dn if not d.startswith(".")]
        for f in fn:
            if f.endswith(".md"):
                existentes.add(str((Path(dp) / f).relative_to(raiz)).removesuffix(".md"))
                existentes.add(f.removesuffix(".md"))
    pontos = []
    for n in notas:
        s, p = note_quality(n, existentes)
        pontos.append((s, n["rel"], p))
    pontos.sort()
    media = sum(s for s, _, _ in pontos) / len(pontos) if pontos else 0
    print(f"Notas: {len(pontos)}. Média: {media:.0f}/100. Pesos: estrutura 35, conteúdo 30, completude 20, conexões 15.")
    print(f"As {min(top, len(pontos))} mais fracas:")
    for s, rel, p in pontos[:top]:
        print(f"{s:3d}  {rel}\n       " + ("; ".join(p) or "nada a corrigir"))
    print("\nSó leitura: nada foi alterado. Corrigir só com o 'pode' (memory_patch_page).")
    return 0


# Formatos conhecidos de segredo. Só regras de baixo ruído; "senha em texto" é a única que pode dar falso alarme.
REGRAS_SEGREDO = {
    "chave privada": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"),
    "chave de API (sk-)": re.compile(r"\bsk-(?:ant-|proj-|svcacct-)?[A-Za-z0-9_-]{30,}"),
    "token do GitHub": re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})"),
    "chave AWS": re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    "token do Slack": re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{20,}"),
    "URL com usuário e senha": re.compile(r"https?://[^\s/@]+:[^\s/@]+@"),
    "token Bearer": re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._~+/=-]{30,}"),
    "possível senha em texto": re.compile(r"(?i)\b(?:senha|password|passwd|secret|token)\b\s*[:=]\s*['\"]?[^\s'\"<>{}\[\]]{8,}"),
}
PULAR_DIRS = {".git", ".trash", "node_modules"}


def cmd_secrets(raiz: Path) -> int:
    achados: list[tuple[str, int, str]] = []
    varridos = 0
    for atual, dirs, arquivos in os.walk(raiz):
        dirs[:] = [d for d in dirs if d not in PULAR_DIRS]
        for nome in arquivos:
            caminho = Path(atual) / nome
            rel = caminho.relative_to(raiz)
            plugin_obsidian = rel.parts[:2] == (".obsidian", "plugins") and nome.endswith(".json")
            if not (nome.endswith(".md") or plugin_obsidian):
                continue
            varridos += 1
            try:
                linhas = caminho.read_text(encoding="utf-8", errors="replace").splitlines()
            except OSError:
                continue
            for n, linha in enumerate(linhas, 1):
                for regra, padrao in REGRAS_SEGREDO.items():
                    if padrao.search(linha):
                        achados.append((str(rel), n, regra))
    print(f"Arquivos varridos: {varridos}")
    if not achados:
        print("Nenhum segredo encontrado nos formatos conhecidos.")
    else:
        print(f"{len(achados)} ocorrência(s) (arquivo:linha  regra; o texto não é mostrado):")
        for rel, n, regra in achados[:50]:
            print(f"  {rel}:{n}  {regra}")
        if len(achados) > 50:
            print(f"  ... e mais {len(achados) - 50}")
    print("\nSó leitura: nada foi alterado nem apagado. Remover um segredo só com o 'pode' (memory_patch_page);"
          "\nchave que apareceu em nota deve ser considerada vazada e trocada na origem.")
    return 1 if achados else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("modo", choices=["dup", "quality", "secrets"])
    ap.add_argument("--vault", default=str(Path.home() / "vault" / "secondbrain"))
    ap.add_argument("--min", type=float, default=0.4)
    ap.add_argument("--top", type=int, default=10)
    a = ap.parse_args()
    raiz = Path(a.vault).expanduser()
    if not raiz.is_dir():
        print(f"cofre não encontrado: {raiz}", file=sys.stderr)
        return 2
    if a.modo == "dup":
        return cmd_dup(raiz, a.min)
    if a.modo == "secrets":
        return cmd_secrets(raiz)
    return cmd_quality(raiz, a.top)


if __name__ == "__main__":
    sys.exit(main())
