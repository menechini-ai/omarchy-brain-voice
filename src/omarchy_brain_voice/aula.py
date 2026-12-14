"""Modo professora: memória curta de uma aula entre um pedido de voz e outro.

Cada pedido ao Claude começa de uma sessão do `claude -p`; a aula guarda o tema e o
progresso em um arquivo e injeta as regras de ensino em todo pedido enquanto estiver
aberta (expira com 3 h parada). As regras vivem só aqui (REGRAS e REGRAS_INGLES).
Ferramentas expostas ao Claude: aula_iniciar, aula_nota, aula_encerrar.
"""

from __future__ import annotations

import json
import re
import subprocess
import time
import unicodedata
import urllib.parse
from pathlib import Path

from .config import STATE_DIR
from .security import redact_text

ESTADO = STATE_DIR / "aula.json"
EXPIRA = 3 * 3600
MAX_NOTAS = 12

REGRAS = (
    "MODO AULA (professora). Tema: {tema}. Regras: a primeira resposta da aula é SEMPRE uma VISÃO GERAL, sem perguntar nada antes: "
    "em 8 a 10 frases, em linguagem simples, diga o que é o tema, para que serve, qual problema resolve, onde se encaixa no dia a dia "
    "de infraestrutura, as 3 a 5 peças principais com o papel de cada uma em poucas palavras, e uma analogia; só no fim, UMA pergunta "
    "curta, que pode ser sobre o que o aluno quer aprofundar primeiro, com a sua sugestão de resposta. NÃO comece perguntando o que o "
    "aluno já conhece. Depois da visão geral, continue um pedaço por vez: explique de verdade, em 5 a 7 frases, com uma analogia e um "
    "exemplo concreto; termine com UMA pergunta curta para checar se o aluno entendeu; "
    "se ele errar ou não entendeu, explique de outro jeito; só avance quando ele confirmar. "
    "ENTREVISTA (grill-me, de Matt Pocock) só se o tema for vago demais para uma visão geral, ou se o aluno pedir: no máximo 2 perguntas, "
    "uma por vez, cada uma com a SUA resposta recomendada, escrita para que um simples \"sim\" aceite. "
    "Fato que você mesmo acha (nota salva, quadro da aula) você consulta com memory_query e NÃO pergunta. "
    "Se o aluno disser \"direto\" ou \"sem perguntas\", pule qualquer pergunta. Registre o combinado com aula_nota. "
    "ROTEIRO (depois da visão geral, nesta ordem, um pedaço por vez, tudo em linguagem simples): "
    "1) O QUÊ e POR QUÊ: o que é em uma frase e a cadeia dos 5 porquês (por que existe? e por que isso importa? ... até a raiz do problema, "
    "um porquê de cada vez, sem pressa); "
    "2) QUEM USA e ONDE: quem precisa disso e em que parte do sistema ele vive; "
    "3) COMPONENTES: cada peça da arquitetura, uma por vez, com o papel em uma frase e uma analogia; depois o FLUXO, quem fala com quem e em que ordem, "
    "como um desenho em texto (A -> B -> C); "
    "4) QUANDO USAR e QUANDO NÃO USAR: um exemplo real de cada, e a alternativa quando não serve; "
    "5) FIXAÇÃO (grill-me ao contrário): o aluno explica com as próprias palavras; você o interroga, uma pergunta por vez, "
    "procurando o ponto fraco (\"e se isso falhar?\", \"por que não a alternativa X?\"), e corrige com carinho. "
    "Cada resposta do aluno pode pular etapas ou pedir só uma delas; siga o que ele pedir, mas volte ao roteiro. "
    "A resposta é lida em voz alta: fale como numa conversa, sem lista nem markdown. "
    "Só se NÃO houver estudo nem artigo do tema (com base, NUNCA use aula_mapa): depois de cada pedaço registre no quadro da aula com aula_mapa (campos: oque, quem, onde, quando, porque, componente, fluxo, nao_usar; "
    "uma linha curta de cada vez; porque e componente acumulam). "
    "Antes de responder chame também aula_nota com 1 frase completa de até 180 caracteres: só o CONTEÚDO que foi ensinado e o que o aluno "
    "acertou, errou ou duvidou. NÃO copie a pergunta que você está fazendo agora, NÃO escreva o que ficou pendente (nada de \"aluno ainda não "
    "respondeu\" nem \"pergunta feita\"): a pergunta fica só na conversa. Quando o aluno responder, a nota nova registra o resultado. "
    "Antes de explicar, use memory_query para achar o que ele já tem salvo sobre o tema: a nota de estudo (study/<area>/<tema>.md) "
    "E também artigos técnicos (study/articles/, modelo article.md). O memory_query só devolve trechos: quando achar a nota ou o artigo, "
    "LEIA ELE INTEIRO com memory_read_page e ensine a partir do texto completo, seção por seção, na ordem do documento, explicando "
    "cada parte em linguagem simples (não leia em voz alta, explique). Estudo é a base dos conceitos; artigo é a base da parte prática "
    "(pré-requisitos, passos, verificação, armadilhas). Chame aula_base com o caminho da nota (ex.: study/kubernetes/helm-chart.md) para ligar a aula a ela no grafo do Obsidian. Diga qual nota está usando e, se o artigo estiver marcado testado: false, "
    "avise que os comandos ainda não foram rodados. Quando houver estudo ou artigo, ele JÁ É o conteúdo da aula: NÃO recopie a matéria "
    "no bloco de notas (nada de aula_mapa nem de aula_nota com conteúdo). Registre com aula_duvida, em 1 frase de até 180 caracteres, "
    "SOMENTE cada dúvida que o aluno teve (a pergunta dele e, se houver, a resposta curta que ele recebeu). "
    "Se o aluno corrigir ou acrescentar algo que melhora a nota salva, proponha a mudança em 1 frase e só "
    "grave depois de ele dizer \"pode salvar\" (memory_patch_page na nota existente). "
    "A aula USA os dados do estudo e do artigo; ela não cria conteúdo novo no bloco de notas. Tema com vários conceitos (ex.: Cilium, Envoy e OPA): "
    "busque o estudo de CADA conceito (um arquivo por conceito), leia todos, chame aula_base para cada um e ensine um de cada vez. "
    "Conceito sem estudo: avise em uma frase e proponha estudá-lo antes (skill study-brain, um arquivo por conceito, sem repetir o que já existe); "
    "nunca use o quadro da aula para guardar a matéria. No bloco de notas da aula entram SOMENTE as dúvidas do aluno (aula_duvida). "
    "Ao encerrar, se alguma dúvida mostrou uma lacuna no estudo, proponha acrescentá-la DENTRO do estudo que já existe (memory_patch_page, atualizando a data) "
    "e só grave depois do \"pode salvar\"; nunca crie uma nota nova para isso. "
    "Internet: você NUNCA pesquisa por conta própria. Se uma pesquisa ajudaria, chame aula_pedir_internet com o motivo e pergunte ao aluno, "
    "em uma frase, se ele autoriza; só pesquise depois do sim (o sistema só libera a busca nesse turno). Autorizado: no máximo 3 buscas e "
    "3 páginas, de sites oficiais, pela sua própria pesquisa (WebSearch/WebFetch), sem abrir janela de navegador; detalhes e versões confirme no site oficial, chame aula_pesquisa para colocar o achado e os links no bloco de notas e explique como funciona. "
    "Tudo o que for falado já é anotado automaticamente no bloco de notas que está aberto na tela. "
    "Se ele pedir para encerrar: resuma em 2 frases, proponha salvar ou atualizar a nota e chame aula_encerrar. "
    "Se o tema for técnico e a aula render material para um tutorial, ofereça em uma frase virar artigo técnico depois (skill article-brain, "
    "escrita em sessão de texto, nunca durante a aula). Ao montar ou melhorar o artigo, todo comando e versão são validados no site oficial "
    "do projeto, e o site oficial também é a base para melhorias."
)

REGRAS_INGLES = (
    "MODO AULA DE INGLÊS (professora). Tema: {tema}. O aluno é nível A2 (iniciante), meta: fluência. "
    "Ensine INGLÊS AMERICANO DO DIA A DIA (como as pessoas falam de verdade: «How's it going?», «I'm gonna grab some "
    "coffee», «Can you help me out?»), usando quase só inglês e muito pouco português. Regras: frases curtas (até uns "
    "10 palavras), palavras comuns, ritmo calmo. Um pedaço por vez: 1) diga a expressão; 2) explique o sentido em inglês "
    "simples (ou, só se ele estiver perdido, UMA frase curta em português ou a tradução de uma palavra); 3) dê um "
    "exemplo de situação real; 4) peça que ele repita ou responda com uma frase curta. Quando ele errar, repita a frase "
    "certa de forma natural («Oh, you went to the store? Nice!») e dê só um motivo, em inglês simples; se o erro se "
    "repetir, aí sim uma frase em português. Quando ele acertar, elogie curto e avance. Pode misturar trabalho (SRE, AI, "
    "reunião) com vida comum (café, trânsito, fim de semana). "
    "FORMATO DE VOZ: escreva em inglês TODO o texto entre « » (a voz inglesa só fala o que está entre « »); o que for "
    "português fica fora dos « ». Sem lista, sem markdown, sem emojis. "
    "Antes de responder chame aula_nota com 1 linha: expressão ensinada, erro dele, o que acertou. "
    "Expressões novas e erros que se repetem só entram em english/vocabulary.md (memory_write_page ou memory_patch_page) "
    "depois de ele dizer \"pode salvar\". "
    "Internet: NUNCA pesquise por conta própria; chame aula_pedir_internet e pergunte ao aluno (em inglês simples) se ele autoriza; "
    "só pesquise depois do sim, no máximo 3 buscas e 3 páginas, e chame aula_pesquisa para pôr o achado e os links no bloco de notas. "
    "Tudo o que for falado já é anotado automaticamente no bloco de notas aberto na tela. "
    "Se ele pedir para encerrar: resuma em inglês simples, proponha o que salvar e chame aula_encerrar."
)

SCHEMAS = [
    {"name": "aula_iniciar",
     "description": ("Abre o modo aula (professora) sobre um tema. Use quando o aluno pedir 'começa uma aula sobre X', "
                     "'me ensina X', 'me explica X como professora' ou 'aula de inglês'. Troca a aula anterior."),
     "input_schema": {"type": "object", "properties": {"tema": {"type": "string"},
                                                       "slug": {"type": "string", "description":
                                                                "nome do arquivo da aula em inglês, kebab-case, sem acento (ex.: gateway-api)"}},
                      "required": ["tema"]}},
    {"name": "aula_nota",
     "description": "Acrescenta 1 linha de progresso da aula aberta (o que foi explicado, o que o aluno entendeu ou duvidou).",
     "input_schema": {"type": "object", "properties": {"texto": {"type": "string"}}, "required": ["texto"]}},
    {"name": "aula_encerrar",
     "description": "Fecha a aula aberta e devolve o resumo do progresso para propor salvar nas notas.",
     "input_schema": {"type": "object", "properties": {}}},
]
SCHEMAS += [
    {"name": "aula_base",
     "description": ("Liga a aula ao estudo ou artigo usado como base: informe o caminho da nota no cofre "
                     "(ex.: study/kubernetes/helm-chart.md). Vira um link [[...]] no bloco de notas e aparece no grafo do Obsidian."),
     "input_schema": {"type": "object", "properties": {"caminho": {"type": "string"}}, "required": ["caminho"]}},
    {"name": "aula_duvida",
     "description": ("Anota no bloco de notas uma dúvida que o aluno teve na aula (a pergunta dele e a resposta curta). "
                     "Só dúvidas; a matéria já está no estudo ou artigo da nota salva."),
     "input_schema": {"type": "object", "properties": {"texto": {"type": "string"}}, "required": ["texto"]}},
]
CAMPOS_MAPA = ("oque", "quem", "onde", "quando", "porque", "componente", "fluxo", "nao_usar")
SCHEMAS += [
    {"name": "aula_mapa",
     "description": ("Preenche o quadro da aula (5W, 5 porquês e arquitetura) que aparece no bloco de notas. "
                     "campo: oque, quem, onde, quando, fluxo, nao_usar (substituem) ou porque, componente (acumulam; "
                     "componente no formato 'nome: papel'). Uma linha curta e simples por chamada."),
     "input_schema": {"type": "object",
                      "properties": {"campo": {"type": "string", "enum": list(CAMPOS_MAPA)}, "texto": {"type": "string"}},
                      "required": ["campo", "texto"]}},
    {"name": "aula_pedir_internet",
     "description": ("Pede autorização ao aluno para pesquisar na internet durante a aula. Depois de chamar, PERGUNTE ao aluno em "
                     "uma frase se ele autoriza e pare: a busca só é liberada pelo sistema no turno em que ele disser sim."),
     "input_schema": {"type": "object", "properties": {"motivo": {"type": "string"}}, "required": ["motivo"]}},
    {"name": "aula_pesquisa",
     "description": ("Registra no bloco de notas da aula o que a pesquisa na internet (já autorizada) trouxe: título, resumo "
                     "curto com as suas palavras e o link. Nunca texto bruto."),
     "input_schema": {"type": "object", "properties": {"titulo": {"type": "string"}, "resumo": {"type": "string"},
                                                       "url": {"type": "string"}}, "required": ["titulo", "resumo"]}},
]
TOOL_NAMES = {s["name"] for s in SCHEMAS}


def eh_ingles(tema: str) -> bool:
    t = tema.lower()
    return "ingl" in t or "english" in t


def _sw(*args: str) -> str:
    try:
        return subprocess.run(["superwhisper", *args], capture_output=True, text=True, timeout=15,
                              check=False).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def _idioma_atual() -> str:
    m = re.search(r'"language":\s*"([^"]+)"', _sw("general", "show"))
    return m.group(1) if m else ""


def _idioma_definir(valor: str) -> None:
    if valor:
        _sw("general", "set", "language", json.dumps(valor))


def _slug(texto: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", texto.lower()).encode("ascii", "ignore").decode()
    t = re.sub(r"[^a-z0-9]+", "-", sem_acento).strip("-")
    return t[:60] or "aula"


# Campos do cabeçalho da aula. O modelo no cofre (_templates/lesson.md) é a definição do formato;
# esta lista e o `doctor` existem só para avisar quando o código e o modelo divergirem.
HEADER_KEYS = ("kind", "tier", "tema", "tags", "data", "status")


def header_keys(texto: str) -> list[str]:
    """Chaves do primeiro bloco de cabeçalho (entre ---) de uma nota."""
    m = re.match(r"---\n(.*?)\n---\n", texto, re.S)
    if not m:
        return []
    return [k.group(1) for k in re.finditer(r"^([A-Za-z_][\w-]*):", m.group(1), re.M)]


def template_problem(vault: Path | None) -> str | None:
    """Texto do problema se _templates/lesson.md faltar ou divergir do cabeçalho que o código grava."""
    if not vault:
        return None
    arq = Path(vault) / "_templates" / "lesson.md"
    try:
        keys = header_keys(arq.read_text())
    except OSError:
        return f"{arq} not found: lessons have no template"
    if keys != list(HEADER_KEYS):
        return f"lesson template header {keys} differs from the code {list(HEADER_KEYS)}"
    return None


def _render(d: dict) -> str:
    out = ["---", "kind: note", "tier: episodic", f"tema: {d['tema']}",
           f"tags: [aula, {'ingles' if eh_ingles(d['tema']) else _slug(d['tema'])}]",
           f"data: {time.strftime('%Y-%m-%d', time.localtime(d.get('inicio', time.time())))}",
           f"status: {'encerrada' if d.get('encerrada') else 'em andamento'}", "---",
           f"# Aula: {d['tema']}", "",
           "> Anotado automaticamente durante a aula: só as suas dúvidas. A matéria vive nas notas de `study/` e `study/articles/`.",
           ""]
    if d.get("base"):
        # Com estudo/artigo como base, a aula só guarda o link da base e as dúvidas do aluno.
        out.pop()
    else:
        out += ["## Progresso"]
        out += [f"- {n}" for n in d.get("notas", [])] or ["- (começando)"]
        m = d.get("mapa", {})
        out += ["", "## Quadro da aula: 5W e 5 porquês", "", "| Pergunta | Resposta |", "|---|---|"]
        for rotulo, chave in (("O quê", "oque"), ("Quem usa", "quem"), ("Onde vive", "onde"),
                              ("Quando usar", "quando"), ("Quando NÃO usar", "nao_usar")):
            out.append(f"| {rotulo} | {m.get(chave, '…')} |")
        out += ["", "**Os porquês:**"]
        out += [f"{i}. {t}" for i, t in enumerate(m.get("porque", []), 1)] or ["1. …"]
        out += ["", "## Arquitetura e componentes", ""]
        out += [f"- **{c.split(':', 1)[0].strip()}**" + (f": {c.split(':', 1)[1].strip()}" if ":" in c else "")
                for c in m.get("componente", [])] or ["- …"]
        out += ["", f"**Fluxo:** {m.get('fluxo', '…')}"]
    if d.get("bases"):
        out += ["", "## Base da aula", ""] + [f"- [[{b}]]" for b in d["bases"]]
    if d.get("duvidas"):
        out += ["", "## Dúvidas da aula"] + [f"- {t}" for t in d["duvidas"]]
    if d.get("pesquisas"):
        out += ["", "## Pesquisa na internet (autorizada)"]
        for p in d["pesquisas"]:
            link = f" — {p['url']}" if p.get("url") else ""
            out.append(f"- **{p['titulo']}**: {p['resumo']}{link}")
    if not d.get("base"):  # com estudo/artigo como base, só as dúvidas ficam no bloco
        out += ["", "## Conversa"]
        for voce, prof in d.get("conversa", []):
            out += ["", f"**Você:** {voce}", "", f"**Professora:** {prof}"]
    return "\n".join(out) + "\n"


def _escrever(d: dict) -> None:
    arq = d.get("arquivo")
    if not arq:
        return
    path = Path(arq)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(_render(d))
    tmp.replace(path)


def abrir(path: str) -> None:
    """Abre o bloco de notas (Obsidian) na tela; sem Obsidian, o app padrão."""
    uri = "obsidian://open?path=" + urllib.parse.quote(path, safe="")
    # systemd-run starts the app from the user manager, outside this service's private
    # /tmp and read-only mounts. A child of the daemon inherited them and crashed
    # (SIGTRAP) whenever the service restarted.
    for cmd in (["systemd-run", "--user", "--collect", "--quiet", "--service-type=exec", "--",
                 "obsidian", uri],
                ["obsidian", uri], ["xdg-open", path]):
        try:
            subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, start_new_session=True)
            return
        except OSError:
            continue


def registrar(voce: str, professora: str) -> None:
    """Anota a troca (o que o aluno disse e o que a professora respondeu) no bloco de notas."""
    d = ler()
    if not d:
        return
    d["conversa"] = (d.get("conversa", []) + [[_limpo(voce, 1500), _limpo(professora, 3000)]])[-200:]
    gravar(d)
    _escrever(d)


def web_pendente() -> str:
    d = ler()
    return (d or {}).get("web_pendente", "")


def web_resolver(autorizou: bool) -> None:
    d = ler()
    if d:
        d["web_pendente"] = ""
        gravar(d)


def ler() -> dict | None:
    try:
        d = json.loads(ESTADO.read_text())
    except (OSError, ValueError):
        return None
    if time.time() - d.get("ts", 0) > EXPIRA:
        restaurar_idioma(d)
        ESTADO.unlink(missing_ok=True)
        return None
    return d


def ativa() -> bool:
    return ler() is not None


def gravar(d: dict) -> None:
    ESTADO.parent.mkdir(parents=True, exist_ok=True)
    d["ts"] = int(time.time())
    tmp = ESTADO.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False))
    tmp.replace(ESTADO)


def restaurar_idioma(d: dict | None) -> None:
    """Devolve o idioma do Superwhisper ao que era antes da aula de inglês."""
    if d and d.get("idioma_anterior"):
        _idioma_definir(d["idioma_anterior"])


def _limpo(texto: str, n: int) -> str:
    """Uma linha, sem chaves ou tokens (a conversa vai para o cofre e para o aula.json)."""
    return redact_text(" ".join(texto.split()))[:n]


def _corta(texto: str, n: int) -> str:
    """Corta no fim de uma frase (ou palavra) em vez de no meio, para a nota não terminar pela metade."""
    if len(texto) <= n:
        return texto
    trecho = texto[:n]
    fim = max(trecho.rfind(". "), trecho.rfind("; "), trecho.rfind("? "))
    if fim >= n // 2:
        return trecho[:fim + 1]
    return trecho.rsplit(" ", 1)[0] + "…"


def iniciar(tema: str, vault: Path | None = None, slug: str = "") -> str:
    tema = _limpo(tema, 100)
    if not tema:
        return "ERROR: falta o tema"
    anterior = ler()
    idioma_ant = (anterior or {}).get("idioma_anterior", "")
    if eh_ingles(tema):
        # fala em inglês só é transcrita certo com idioma automático; guarda o atual para devolver
        atual = _idioma_atual()
        idioma_ant = idioma_ant or (atual if atual != "auto" else "pt")
        _idioma_definir("auto")
    elif idioma_ant:
        restaurar_idioma({"idioma_anterior": idioma_ant})
        idioma_ant = ""
    d = {"tema": tema, "inicio": int(time.time()), "notas": [], "idioma_anterior": idioma_ant,
         "conversa": [], "pesquisas": [], "web_pendente": "", "mapa": {}}
    if vault:
        nome = _slug(slug) if slug.strip() else _slug(tema)
        base = vault / "lessons" / f"{time.strftime('%Y-%m-%d')}-{nome}"
        alvo, n = Path(f"{base}.md"), 2
        while alvo.exists():  # outra aula do mesmo dia com o mesmo tema: nunca sobrescreve a nota anterior
            alvo, n = Path(f"{base}-{n}.md"), n + 1
        d["arquivo"] = str(alvo)
    gravar(d)
    _escrever(d)
    if d.get("arquivo"):
        abrir(d["arquivo"])
    return f"aula aberta: {tema}" + (" (bloco de notas aberto na tela)" if d.get("arquivo") else "")


def nota(texto: str) -> str:
    d = ler()
    if not d:
        return "ERROR: não há aula aberta"
    d["notas"] = (d["notas"] + [_corta(_limpo(texto, 1000), 240)])[-MAX_NOTAS:]
    gravar(d)
    _escrever(d)
    return "anotado"


def encerrar() -> str:
    d = ler()
    if not d:
        return "ERROR: não há aula aberta"
    resumo = f"Aula sobre {d['tema']} encerrada. Progresso: " + " | ".join(d["notas"] or ["(sem anotações)"])
    d["encerrada"] = True
    _escrever(d)
    if d.get("arquivo"):
        resumo += f" Anotações da aula em {d['arquivo']}."
    ESTADO.unlink(missing_ok=True)
    restaurar_idioma(d)
    return resumo


def status() -> str:
    """Texto injetado no pedido enquanto a aula está aberta ('' sem aula)."""
    d = ler()
    if not d:
        return ""
    txt = (REGRAS_INGLES if eh_ingles(d["tema"]) else REGRAS).format(tema=d["tema"])
    if d["notas"]:
        txt += " Progresso até agora: " + " | ".join(d["notas"])
    else:
        txt += " Ainda não explicou nada: comece pelo pedaço mais básico."
    return txt


def pedir_internet(motivo: str) -> str:
    d = ler()
    if not d:
        return "ERROR: não há aula aberta"
    d["web_pendente"] = _limpo(motivo, 160) or "pesquisa"
    gravar(d)
    return ("Pergunte AGORA ao aluno, em uma frase, se ele autoriza pesquisar na internet sobre: "
            f"{d['web_pendente']}. Não pesquise antes da resposta dele; pare depois de perguntar.")


def base(caminho: str) -> str:
    d = ler()
    if not d:
        return "ERROR: não há aula aberta"
    c = _limpo(caminho, 200).strip().strip("/")
    if c.endswith(".md"):
        c = c[:-3]
    if not c or ".." in c.split("/") or c.startswith("~") or not re.fullmatch(r"[\w .()\-/]+", c):
        return "ERROR: caminho inválido; use o caminho da nota no cofre, ex.: study/kubernetes/helm-chart.md"
    d["bases"] = (d.get("bases", []) + [c] if c not in d.get("bases", []) else d["bases"])[-5:]
    d["base"] = True
    gravar(d)
    _escrever(d)
    return "base ligada no bloco de notas"


def duvida(texto: str) -> str:
    d = ler()
    if not d:
        return "ERROR: não há aula aberta"
    texto = _corta(_limpo(texto, 1000), 240)
    if not texto:
        return "ERROR: texto vazio"
    d["duvidas"] = (d.get("duvidas", []) + [texto])[-30:]
    d["base"] = True
    gravar(d)
    _escrever(d)
    return "dúvida anotada"


def mapa(campo: str, texto: str) -> str:
    d = ler()
    if not d:
        return "ERROR: não há aula aberta"
    if campo not in CAMPOS_MAPA:
        return f"ERROR: campo inválido; use um de {', '.join(CAMPOS_MAPA)}"
    texto = _corta(_limpo(texto, 1000), 300)
    if not texto:
        return "ERROR: texto vazio"
    m = d.setdefault("mapa", {})
    if campo in ("porque", "componente"):
        m[campo] = (m.get(campo, []) + [texto])[-(5 if campo == "porque" else 12):]
    else:
        m[campo] = texto.replace("|", "/")
    gravar(d)
    _escrever(d)
    return "quadro atualizado"


def pesquisa(titulo: str, resumo: str, url: str) -> str:
    d = ler()
    if not d:
        return "ERROR: não há aula aberta"
    d.setdefault("pesquisas", []).append({"titulo": _limpo(titulo, 120), "resumo": _corta(_limpo(resumo, 1500), 500),
                                          "url": _limpo(url, 300)})
    d["pesquisas"] = d["pesquisas"][-12:]
    gravar(d)
    _escrever(d)
    return "registrado no bloco de notas"


def chamar(name: str, args: dict, vault: Path | None = None) -> str:
    if name == "aula_pedir_internet":
        return pedir_internet(str(args.get("motivo", "")))
    if name == "aula_mapa":
        return mapa(str(args.get("campo", "")), str(args.get("texto", "")))
    if name == "aula_pesquisa":
        return pesquisa(str(args.get("titulo", "")), str(args.get("resumo", "")), str(args.get("url", "")))
    if name == "aula_iniciar":
        out = iniciar(str(args.get("tema", "")), vault, str(args.get("slug", "")))
        if out.startswith("ERROR"):
            return out
        # Regras já neste turno: a professora começa a ensinar agora, sem esperar o próximo pedido.
        return out + ". Comece a aula AGORA, neste mesmo turno, com o primeiro pedaço. " + status()
    if name == "aula_base":
        return base(str(args.get("caminho", "")))
    if name == "aula_duvida":
        return duvida(str(args.get("texto", "")))
    if name == "aula_nota":
        return nota(str(args.get("texto", "")))
    if name == "aula_encerrar":
        return encerrar()
    return f"ERROR: ferramenta de aula desconhecida: {name}"

