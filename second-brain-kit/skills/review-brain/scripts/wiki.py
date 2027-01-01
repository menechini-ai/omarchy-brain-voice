#!/usr/bin/env python3
"""Helpers para ler e gravar páginas do wiki ai-memory (projeto secondbrain) sem passar o texto pelo chat."""
import json, re, subprocess
from pathlib import Path

WIKI = (Path.home() / "vault" / "secondbrain").resolve()   # o cofre é um atalho para a pasta do wiki do ai-memory

def miniyaml(txt):
    d, key = {}, None
    for l in txt.splitlines():
        m = re.match(r"^([A-Za-z_]+):\s*(.*)$", l)
        if m and not l.startswith(" "):
            key, v = m.group(1), m.group(2).strip()
            if v.startswith('"') and v.endswith('"'):
                v = v[1:-1].replace('\\"', '"')
            if v.startswith("[") and v.endswith("]"):
                v = [x.strip().strip("\"'") for x in v[1:-1].split(",") if x.strip()]
            d[key] = v if v else []
        elif key and l.lstrip().startswith("- ") and isinstance(d.get(key), list):
            d[key].append(l.lstrip()[2:].strip())
    return d

def read(rel):
    caminho = WIKI / rel
    if not caminho.is_file():
        raise FileNotFoundError(f"nota não encontrada: {caminho}")
    try:
        t = caminho.read_text(encoding="utf-8")
    except OSError as e:
        raise OSError(f"falha ao ler {caminho}: {e}") from e
    m = re.match(r"^---\n(.*?)\n---\n", t, re.S)
    meta = miniyaml(m.group(1)) if m else {}
    return meta, t[m.end():] if m else t

def call(tool, args):
    if not isinstance(tool, str) or not tool:
        raise ValueError("ferramenta ai-memory vazia")
    if not isinstance(args, dict):
        raise ValueError("argumentos da ferramenta devem ser um objeto JSON")
    try:
        r = subprocess.run(["ai-memory", "call", tool, json.dumps(args, ensure_ascii=False)],
                           capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.SubprocessError) as e:
        return 1, f"error: {e}"
    out = (r.stdout + r.stderr)
    if r.returncode != 0 or '"ok":false' in out or "error" in out.lower().split("info")[0]:
        pass
    return r.returncode, out

def write(rel, body, meta):
    args = {"workspace": "default", "project": "secondbrain", "path": rel, "body": body,
            "kind": meta.get("kind", "concept"), "tier": meta.get("tier", "semantic"),
            "abstract": meta.get("abstract"), "entities": meta.get("entities", []),
            "tags": meta.get("tags", [])}
    if str(meta.get("pinned", "")).lower() == "true":
        args["pinned"] = True
    return call("memory_write_page", args)

def delete(rel):
    return call("memory_delete_page", {"workspace": "default", "project": "secondbrain", "path": rel})
