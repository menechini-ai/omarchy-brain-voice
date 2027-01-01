#!/usr/bin/env python3
"""Normaliza a lista de fontes de uma nota para o formato aninhado titulo/url/acesso."""
import re
import sys

sys.path.insert(0, __file__.rsplit("/", 1)[0] if "/" in __file__ else ".")
import wiki


def conv(line):
    l = line.strip()[2:].strip()
    m = re.match(r'^\{titulo:\s*"(.*)",\s*url:\s*"(.*)",\s*acesso:\s*"(.*)"\}$', l)
    if m:
        return m.groups()
    l = l.strip('"')
    parts = [p.strip() for p in l.split(" | ")]
    if len(parts) == 3:
        return parts[0], parts[1], parts[2].replace("acesso ", "")
    return None


def main() -> int:
    if len(sys.argv) < 2:
        raise ValueError("informe ao menos uma nota: normalize_sources.py NOTA.md [...]")
    for path in sys.argv[1:]:
        try:
            meta, body = wiki.read(path)
        except (OSError, ValueError) as e:
            print(f"FALHOU ao ler {path}: {e}", file=sys.stderr)
            return 1
        m = re.search(r"^fontes:\n((?:- .*\n)+)", body, re.M)
        if not m:
            print(path, "já está no formato aninhado ou sem fontes")
            continue
        out = []
        for line in m.group(1).splitlines():
            c = conv(line)
            if not c:
                print("não entendi:", line, file=sys.stderr)
                return 1
            out.append(f"  - titulo: {c[0]}\n    url: {c[1]}\n    acesso: {c[2]}")
        body = body[:m.start()] + "fontes:\n" + "\n".join(out) + "\n" + body[m.end():]
        rc, o = wiki.write(path, body, meta)
        print(path, "ok" if rc == 0 else "FALHOU " + o[-200:])
    return 0


if __name__ == "__main__":
    sys.exit(main())
