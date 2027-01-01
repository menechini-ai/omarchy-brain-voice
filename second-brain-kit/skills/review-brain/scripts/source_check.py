#!/usr/bin/env python3
"""Confere os blocos de código de uma nota contra a página oficial (SOMENTE LEITURA; só busca as URLs dadas).

Uso: python3 -I source_check.py NOTA.md URL [URL ...] [--faltando]

Por quê: o resumo que uma ferramenta de leitura devolve pode trocar um campo ou um nome sem avisar.
Este script baixa o HTML da página, tira os blocos <pre>/<code> e confere se cada bloco da nota aparece
na página (ignorando espaços, quebras e a barra de continuação). Resultado por bloco:
  CONFERE      o bloco inteiro está na página
  PARCIAL      só parte das linhas está na página (alguma linha foi editada ou montada por quem escreveu)
  NÃO ACHADO   nenhuma linha está na página (bloco montado, de outra página ou inventado)
--faltando lista também os blocos da página que a nota não tem (para ver passos esquecidos).
Não executa nada do que lê. Use só URLs oficiais.
"""
import html
import re
import sys
import urllib.request
from urllib.parse import urlsplit

TIMEOUT_SEGUNDOS = 40
MIN_CHARS_LINHA = 8
LIMITE_PREVIEW = 70
LIMITE_PREVIEW_FALTANDO = 90
MAX_FALTANDO = 12


def compacto(s: str) -> str:
    s = s.replace("\\\n", "")
    s = re.sub(r"^\s*[$#]\s+", "", s, flags=re.M)
    return re.sub(r"\s+", "", s)


def validar_url(url: str) -> str:
    partes = urlsplit(url)
    if partes.scheme not in ("http", "https") or not partes.netloc:
        raise ValueError(f"URL inválida (use http ou https): {url}")
    return url


def baixar(url: str) -> str:
    url = validar_url(url)
    req = urllib.request.Request(url, headers={"User-Agent": "cofre-fonte-check/1.0"})
    opener = urllib.request.build_opener()
    with opener.open(req, timeout=TIMEOUT_SEGUNDOS) as r:
        return r.read().decode("utf-8", errors="replace")


def blocos_pagina(pagina: str) -> list[str]:
    saida = []
    for x in re.findall(r"<pre.*?</pre>", pagina, re.S):
        x = re.sub(r"<br\s*/?>", "\n", x)
        x = re.sub(r"</(span|div|p)>\s*(?=<(span|div|p)[^>]*class=\"[^\"]*line)", "\n", x)
        saida.append(html.unescape(re.sub(r"<[^>]+>", "", x)).strip())
    return [b for b in saida if b]


def blocos_nota(texto: str) -> list[tuple[int, str]]:
    saida, dentro, ini, buf = [], False, 0, []
    for n, linha in enumerate(texto.splitlines(), 1):
        if linha.lstrip().startswith("```"):
            if dentro:
                saida.append((ini, "\n".join(buf)))
                buf = []
            else:
                ini = n
            dentro = not dentro
        elif dentro:
            buf.append(linha)
    return [(n, b) for n, b in saida if b.strip()]


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) < 2:
        print(__doc__)
        return 2
    nota, urls = args[0], args[1:]
    paginas = []
    for u in urls:
        try:
            paginas += blocos_pagina(baixar(u))
        except Exception as e:
            print(f"FALHOU ao baixar {u}: {e}")
            return 3
    todo = compacto("\n".join(paginas))
    try:
        texto_nota = open(nota, encoding="utf-8").read()
    except OSError as e:
        print(f"FALHOU ao ler {nota}: {e}")
        return 4
    blocos = blocos_nota(texto_nota)
    cont = {"CONFERE": 0, "PARCIAL": 0, "NÃO ACHADO": 0}
    print(f"Página(s): {len(paginas)} blocos de código | Nota: {len(blocos)} blocos")
    for n, b in blocos:
        if compacto(b) in todo:
            r = "CONFERE"
        else:
            linhas = [compacto(l) for l in b.splitlines() if len(compacto(l)) >= MIN_CHARS_LINHA]
            ach = sum(1 for l in linhas if l in todo)
            r = "PARCIAL" if linhas and ach else "NÃO ACHADO"
            if r == "PARCIAL":
                r += f" ({ach}/{len(linhas)} linhas)"
        cont[r.split(" (")[0]] += 1
        print(f"  linha {n:>4}  {r:<22} {b.splitlines()[0][:LIMITE_PREVIEW]}")
    print("Resumo:", ", ".join(f"{k} {v}" for k, v in cont.items()))
    if "--faltando" in sys.argv:
        nota_c = compacto("\n".join(b for _, b in blocos))
        falt = [b for b in paginas if compacto(b) not in nota_c]
        print(f"Blocos da página que a nota não tem ({len(falt)}):")
        for b in falt[:MAX_FALTANDO]:
            print("  -", b.splitlines()[0][:LIMITE_PREVIEW_FALTANDO])
    return 0


if __name__ == "__main__":
    sys.exit(main())
