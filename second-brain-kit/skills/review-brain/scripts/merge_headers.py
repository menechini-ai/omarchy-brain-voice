# Junta o bloco duplo de cabeçalho (ai-memory + modelo) em UM bloco. Uso: python3 -I merge_headers.py [--apply]  (sem --apply só lista)
import re,sys,pathlib
root=pathlib.Path.home()/"vault/secondbrain"
apply="--apply" in sys.argv
skip=set()
def keys(block):
    d={};cur=None
    for l in block.split("\n"):
        m=re.match(r"^([A-Za-z_][\w-]*):",l)
        if m: cur=m.group(1); d[cur]=[l]
        elif cur is not None: d[cur].append(l)
    return d
n=0;changed=[]
for p in sorted(root.rglob("*.md")):
    rel=p.relative_to(root)
    if any(x.startswith(".") or x=="_templates" for x in rel.parts) or p.name in skip: continue
    t=p.read_text()
    m=re.match(r"---\n(.*?)\n---\n---\n(.*?)\n---\n(.*)",t,re.S)
    if not m: continue
    a,b,rest=m.groups()
    ka,kb=keys(a),keys(b)
    out=b.rstrip("\n").split("\n")
    for k,lines in ka.items():
        if k not in kb:
            out+= [l for l in lines if l.strip()!="" or True]
    new="---\n"+"\n".join(out)+"\n---\n"+rest
    # sanidade: todas as chaves de b mantidas
    assert all(k in keys("\n".join(out)) for k in kb),p
    changed.append(str(rel))
    if apply: p.write_text(new)
print(len(changed),"notas com bloco duplo"); print("\n".join(changed[:60]))
