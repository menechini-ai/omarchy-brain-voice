#!/usr/bin/env python3
"""Grava UMA nota de estudo no wiki do ai-memory (projeto secondbrain).

Uso: python3 -I put_page.py <caminho-no-wiki> <arquivo-com-o-texto> [--check]
O texto começa com o cabeçalho (---) do modelo _templates/study.md. --check só valida, não grava.
"""
import re, sys
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import wiki

def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    path, src = sys.argv[1], sys.argv[2]
    check = "--check" in sys.argv
    errs = []
    if not re.fullmatch(r"study/[a-z0-9-]+/[a-z0-9-]+\.md", path):
        errs.append("caminho deve ser study/<area>/<nome-em-ingles-kebab>.md")
    if (wiki.WIKI / path).exists():
        errs.append("a nota já existe; atualize a existente em vez de criar outra")
    body = open(src, encoding="utf-8").read()
    m = re.match(r"^---\n(.*?)\n---\n", body, re.S)
    if not m:
        sys.exit("ERRO: o texto precisa começar com o cabeçalho --- ... ---")
    meta = wiki.miniyaml(m.group(1))
    for k in ("title", "id", "kind", "abstract", "tags", "fontes", "confidence", "created", "updated"):
        if not meta.get(k):
            errs.append(f"cabeçalho sem {k}")
    if re.search(r"<[^<>\n`]{3,}>", re.sub(r"```.*?```", "", body, flags=re.S)):
        errs.append("sobrou campo <...> sem preencher")
    n = len(body.splitlines())
    if n < 100 or n > 320:
        errs.append(f"tamanho {n} linhas (esperado 120 a 300)")
    if not re.search(r"\[\[[^\]]+\]\]", body):
        errs.append("falta link [[nota]] para uma nota existente")
    for l in set(re.findall(r"\[\[([^\]|#]+)", body)):
        l = l.strip()
        if not any(p.stem == l.split("/")[-1] for p in wiki.WIKI.rglob("*.md")) and l != path[:-3].split("/")[-1]:
            errs.append(f"link para nota que não existe: [[{l}]]")
    if errs:
        sys.exit("NÃO GRAVADO:\n- " + "\n- ".join(errs))
    if check:
        print("ok (validação), nada gravado"); return
    meta.setdefault("tier", "semantic")
    rc, out = wiki.write(path, body, meta)
    print("gravado" if rc == 0 else "FALHOU: " + out[-300:])

main()
