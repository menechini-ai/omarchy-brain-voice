#!/usr/bin/env python3
"""Junta o bloco duplo de cabeçalho (ai-memory + modelo) em UM bloco.

Uso: python3 -I merge_headers.py [--apply]  (sem --apply só lista)
"""
import pathlib
import re
import sys

ROOT = pathlib.Path.home() / "vault" / "secondbrain"
MAX_LISTADAS = 60


def keys(block):
    d = {}
    cur = None
    for l in block.split("\n"):
        m = re.match(r"^([A-Za-z_][\w-]*):", l)
        if m:
            cur = m.group(1)
            d[cur] = [l]
        elif cur is not None:
            d[cur].append(l)
    return d


def main() -> int:
    if not ROOT.is_dir():
        raise FileNotFoundError(f"cofre não encontrado: {ROOT}")
    apply = "--apply" in sys.argv
    changed = []
    for p in sorted(ROOT.rglob("*.md")):
        rel = p.relative_to(ROOT)
        if any(x.startswith(".") or x == "_templates" for x in rel.parts):
            continue
        try:
            t = p.read_text(encoding="utf-8")
        except OSError as e:
            print(f"FALHOU ao ler {rel}: {e}", file=sys.stderr)
            continue
        m = re.match(r"---\n(.*?)\n---\n---\n(.*?)\n---\n(.*)", t, re.S)
        if not m:
            continue
        a, b, rest = m.groups()
        ka, kb = keys(a), keys(b)
        out = b.rstrip("\n").split("\n")
        for k, lines in ka.items():
            if k not in kb:
                out += lines
        new = "---\n" + "\n".join(out) + "\n---\n" + rest
        # sanidade: todas as chaves de b mantidas
        assert all(k in keys("\n".join(out)) for k in kb), p
        changed.append(str(rel))
        if apply:
            try:
                p.write_text(new, encoding="utf-8")
            except OSError as e:
                print(f"FALHOU ao gravar {rel}: {e}", file=sys.stderr)
    print(len(changed), "notas com bloco duplo")
    print("\n".join(changed[:MAX_LISTADAS]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
