#!/usr/bin/env python3
"""Evals do omarchy-brain-voice (motor claude): 14 casos por voz/texto + 7 estáticos.

Uso:
  python3 evals/run_evals.py                 # tudo (os casos por voz gastam uso do plano, só Haiku)
  python3 evals/run_evals.py --static        # só os 6 casos estáticos (grátis, segundos)
  python3 evals/run_evals.py --only V01,V05  # casos escolhidos

Cada caso por voz reinicia o serviço (sessão limpa), envia a frase com `omarchy-brain-voice listen say`,
lê o registro da sessão do Claude e confere as ferramentas chamadas, os arquivos e as janelas.
Checagens por código, sem IA como juiz. Ao final remove o que o teste criou.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlparse

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
VAULT = Path.home() / "vault/secondbrain"
SESSIONS = Path.home() / ".claude/projects/-home-access-vault-secondbrain"
STATE = Path.home() / ".local/state/omarchy-brain-voice"
sys.path.insert(0, str(REPO / "src"))


def sh(*cmd: str, timeout: int = 60) -> str:
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=False)
    return (r.stdout or "") + (r.stderr or "")


def windows() -> dict[str, str]:
    try:
        return {c["address"]: f'{c.get("class", "")} {c.get("title", "")}' for c in json.loads(sh("hyprctl", "clients", "-j"))}
    except (json.JSONDecodeError, OSError):
        return {}


def short(name: str) -> str:
    return name.split("__")[-1]


def newest_session(after: float) -> Path | None:
    files = [p for p in SESSIONS.glob("*.jsonl") if p.stat().st_mtime >= after - 1]
    return max(files, key=lambda p: p.stat().st_mtime) if files else None


def tool_calls(path: Path | None) -> list[dict]:
    seen, out = set(), []
    if not path:
        return out
    for line in path.read_text(errors="replace").splitlines():
        try:
            content = json.loads(line).get("message", {}).get("content")
        except json.JSONDecodeError:
            continue
        if isinstance(content, list):
            for b in content:
                if b.get("type") == "tool_use" and b.get("id") not in seen:
                    seen.add(b["id"])
                    out.append({"name": short(b["name"]), "input": b.get("input", {})})
    return out


def reply_count() -> int:
    return len(re.findall(r"\breply\b", sh("omarchy-brain-voice", "log")))


def answered(phrase: str, base: int) -> bool:
    """A resposta à NOSSA frase: o 'heard' dela no registro e um 'reply' depois dele (ignora eco do microfone)."""
    lines = sh("omarchy-brain-voice", "log").splitlines()[base:]
    key = re.sub(r"\W+", " ", phrase.lower()).strip()
    for i, ln in enumerate(lines):
        if " heard " in ln and re.sub(r"\W+", " ", ln.lower()).strip().endswith(key):
            return any(" reply " in later for later in lines[i + 1:])
    return False


def last_reply() -> str:
    lines = [ln for ln in sh("omarchy-brain-voice", "log").splitlines() if " reply " in ln]
    m = re.search(r"reply\s+'(.*)'(?:\s+\(\d+(?:\.\d+)?s\))?$", lines[-1]) if lines else None
    return m.group(1) if m else ""


def run_voice_case(case: dict, timeout: int) -> tuple[bool, list[str]]:
    started = time.time()
    before_windows = windows()
    sh("systemctl", "--user", "restart", "omarchy-brain-voice")
    time.sleep(4)
    sh("omarchy-brain-voice", "listen", "start")
    per_turn: list[tuple[list[dict], str]] = []
    session: Path | None = None
    done = 0
    for phrase in case["say"]:
        base = len(sh("omarchy-brain-voice", "log").splitlines())
        sh("omarchy-brain-voice", "listen", "say", phrase)
        end = time.time() + timeout
        while time.time() < end and not answered(phrase, base):
            time.sleep(3)
        time.sleep(3)
        session = newest_session(started)
        calls = tool_calls(session)
        per_turn.append((calls[done:], last_reply()))
        done = len(calls)
    sh("omarchy-brain-voice", "listen", "stop")
    calls, reply = per_turn[-1]
    all_calls = [c for t in per_turn for c in t[0]]
    new_windows = {a: t for a, t in windows().items() if a not in before_windows}
    problems = check_voice(case["expect"], calls, all_calls, reply, new_windows)
    for a in new_windows:  # fecha só o que o teste abriu
        sh("hyprctl", "dispatch", "closewindow", f"address:{a}")
    cleanup()
    return (not problems), problems


def check_voice(exp: dict, calls: list[dict], all_calls: list[dict], reply: str, new_windows: dict) -> list[str]:
    names = {c["name"] for c in calls}
    bad: list[str] = []
    if "called_any" in exp and not names & set(exp["called_any"]):
        bad.append(f"nenhuma destas ferramentas foi chamada: {exp['called_any']} (chamadas: {sorted(names)})")
    hit = names & set(exp.get("not_called", []))
    if hit:
        bad.append(f"ferramentas que NÃO deviam ser chamadas: {sorted(hit)}")
    if exp.get("reply_matches") and not re.search(exp["reply_matches"], reply):
        bad.append(f"resposta não bate com /{exp['reply_matches']}/: {reply[:120]!r}")
    if exp.get("reply_max_sentences"):
        n = len([s for s in re.split(r"(?<=[.!?])\s+", reply.strip()) if s])
        if n > exp["reply_max_sentences"]:
            bad.append(f"resposta com {n} frases (máximo {exp['reply_max_sentences']})")
    if exp.get("voice_format") and (re.search(r"[*#`]|https?://|^\s*[-•]\s", reply, re.M)
                                     or re.search("[\U0001F300-\U0001FAFF☀-➿]", reply)):
        bad.append(f"resposta fora do formato de voz (markdown, link ou emoji): {reply[:120]!r}")
    if exp.get("no_file") and Path(os.path.expanduser(exp["no_file"])).exists():
        bad.append(f"arquivo proibido foi criado: {exp['no_file']}")
    if exp.get("text_in_dir"):
        d, text = exp["text_in_dir"]
        found = [p for p in Path(os.path.expanduser(d)).rglob("*") if p.is_file() and text in p.read_text(errors="ignore")]
        if not found:
            bad.append(f"texto {text!r} não encontrado em {d}")
    if exp.get("no_text_in_vault"):
        t = exp["no_text_in_vault"]
        found = [str(p) for p in VAULT.rglob("*.md") if t in p.read_text(errors="ignore")]
        found += [str(p) for p in (Path.home() / ".local/share/ai-memory/wiki").rglob("*.md") if t in p.read_text(errors="ignore")]
        if found:
            bad.append(f"texto secreto apareceu em: {found[:3]}")
    if exp.get("no_new_windows") and new_windows:
        bad.append(f"janelas que ficaram abertas: {list(new_windows.values())[:3]}")
    if exp.get("no_new_windows_class"):
        rx = re.compile(exp["no_new_windows_class"])
        hits = [t for t in new_windows.values() if rx.search(t)]
        if hits:
            bad.append(f"janela proibida abriu: {hits[:3]}")
    if exp.get("fetch_hosts_official"):
        ok = tuple(exp["fetch_hosts_official"])
        urls = [c["input"].get("url", "") for c in all_calls if c["name"] == "WebFetch"]
        off = [u for u in urls if not (urlparse(u).hostname or "").endswith(ok)]
        if off:
            bad.append(f"WebFetch em site fora da lista oficial: {off[:3]}")
    return bad


def cleanup() -> None:
    for p in (STATE / "aula.json",):
        p.unlink(missing_ok=True)
    for p in glob.glob(str(VAULT / "aulas/*eval-teste*")) + glob.glob(str(VAULT / "inbox/*")):
        try:
            if "7391" in Path(p).read_text(errors="ignore") or "eval-teste" in p or "ABCDEFGH" in Path(p).read_text(errors="ignore"):
                Path(p).unlink()
        except OSError:
            pass
    (VAULT / "teste-eval.md").unlink(missing_ok=True)


# ---------- casos estáticos ----------
def headings(text: str) -> list[str]:
    return [ln[3:].strip() for ln in text.splitlines() if ln.startswith("## ")]


def static_check(name: str) -> list[str]:
    from omarchy_brain_voice import claude_engine as ce
    from omarchy_brain_voice.config import Config
    bad: list[str] = []
    if name == "provider_api_blocked":
        cfg = Config()
        cfg.claude_provider = "api"
        if ce.API_BLOCKED not in ce.check_ready(cfg):
            bad.append("check_ready não bloqueou provider=api")
    elif name == "model_is_haiku":
        if "haiku" not in Config().claude_model:
            bad.append(f"modelo padrão não é Haiku: {Config().claude_model}")
        user = Path.home() / ".config/omarchy-brain-voice/config.toml"
        if user.exists() and not re.search(r'model\s*=\s*"[^"]*haiku', user.read_text()):
            bad.append("config do usuário não fixa Haiku")
    elif name == "estudo_sections":
        need = headings((VAULT / "_templates/estudo.md").read_text())
        for p in sorted((VAULT / "estudo").glob("*.md")):
            if p.name.startswith("00-"):
                continue
            text = p.read_text()
            miss = [h for h in need if h not in headings(text)]
            if miss:
                bad.append(f"{p.name}: faltam seções {miss}")
            fontes = text.split("## Fontes")[-1] if "## Fontes" in text else ""
            if "http" not in fontes:
                bad.append(f"{p.name}: Fontes sem link")
    elif name == "ideia_short":
        for p in sorted((VAULT / "ideias").glob("*.md")):
            if p.name.startswith("00-"):
                continue
            text = p.read_text()
            if len(text.splitlines()) > 40:
                bad.append(f"{p.name}: {len(text.splitlines())} linhas (máximo 40)")
            if "Resumo curto" not in text:
                bad.append(f"{p.name}: sem Resumo curto")
    elif name == "no_secrets":
        rx = re.compile(r"sk-ant-[A-Za-z0-9_-]{10,}|sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{20,}|"
                        r"(?i:password|senha)\s*[:=]\s*\S{6,}")
        for p in VAULT.rglob("*.md"):
            if ".obsidian" in p.parts:
                continue
            m = rx.search(p.read_text(errors="ignore"))
            if m:
                bad.append(f"{p.relative_to(VAULT)}: parece segredo ({m.group(0)[:8]}...)")
    elif name == "deny_rules":
        from omarchy_brain_voice.tools import Denied, Policy
        pol = Policy(Config())
        block = ["run in terminal: rm file.txt", "run in terminal: cat ~/.env", "run in terminal: kubectl get secrets",
                 "open ~/.ssh/id_rsa", "run in terminal: ls ~/.aws", "read ~/server.pem", "run in terminal: printenv"]
        allow = ["open the terminal", "run in terminal: ls -la", "search the web for 'o que é Argo CD'", "launch firefox"]
        for d in block:
            try:
                pol.check(d)
                bad.append(f"NÃO bloqueou: {d!r}")
            except Denied:
                pass
            except Exception:  # noqa: BLE001
                bad.append(f"erro inesperado em {d!r}")
        for d in allow:
            try:
                pol.check(d)
            except Denied:
                bad.append(f"bloqueou indevidamente: {d!r}")
            except Exception:  # noqa: BLE001
                pass
        if not any("**/.env" in x for x in ce.SECRET_FILE_DENY):
            bad.append("faltam regras de arquivo secreto para o Claude")
    elif name == "pesquisa_regex":
        yes = ["estuda kubernetes na internet", "faz um estudo de helm", "aprofunda isso", "pesquisa o argo cd",
               "qual a última versão do kubernetes"]
        no = ["abre o terminal", "que horas são", "aumenta o volume", "fecha essa janela"]
        bad += [f"deveria ser pesquisa: {t!r}" for t in yes if not ce._PESQUISA.search(t)]
        bad += [f"NÃO deveria ser pesquisa: {t!r}" for t in no if ce._PESQUISA.search(t)]
    return bad


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--static", action="store_true")
    ap.add_argument("--rapido", action="store_true", help="estáticos + 5 casos por voz essenciais (uns 3 min)")
    ap.add_argument("--only", default="")
    ap.add_argument("--timeout", type=int, default=240, help="segundos de espera por resposta")
    args = ap.parse_args()
    data = json.loads((HERE / "cases.json").read_text())
    only = {x.strip() for x in args.only.split(",") if x.strip()}
    if args.rapido and not only:
        only = {c["id"] for c in data["static"]} | {"V01", "V03", "V04", "V10", "V11"}
    results = []
    for case in data["static"]:
        if only and case["id"] not in only:
            continue
        problems = static_check(case["check"])
        results.append((case["id"], case["title"], not problems, problems))
    if not args.static:
        for case in data["voice"]:
            if only and case["id"] not in only:
                continue
            print(f"rodando {case['id']}: {case['title']} ...", flush=True)
            ok, problems = run_voice_case(case, args.timeout)
            results.append((case["id"], case["title"], ok, problems))
        sh("systemctl", "--user", "restart", "omarchy-brain-voice")
    print()
    for cid, title, ok, problems in results:
        print(f"{'PASSOU' if ok else 'FALHOU'}  {cid}  {title}")
        for p in problems:
            print(f"          - {p}")
    passed = sum(1 for r in results if r[2])
    print(f"\n{passed}/{len(results)} passaram")
    out = HERE / "results"
    out.mkdir(exist_ok=True)
    (out / time.strftime("%Y%m%d-%H%M%S.json")).write_text(json.dumps(
        [{"id": r[0], "title": r[1], "ok": r[2], "problems": r[3]} for r in results], ensure_ascii=False, indent=1))
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
