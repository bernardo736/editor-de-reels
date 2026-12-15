"""textos.py <plano.json> <palavras_corte.json> <pasta_motion> : gera 2 projetos HyperFrames (tras, frente)
plano: {total_quadros, gigantes:[{id,ini,fim,saida,linhas:[{t,tam,y,quando,tipo}]}], legendas:[[i0,i1]], y_legenda:[[ini,y]]}
opcional: destaques:[indices de palavras] + cor_destaque:"#hex" (palavra da legenda colorida, em 800)"""
import sys, json, os, html, shutil
pl, w = json.load(open(sys.argv[1])), json.load(open(sys.argv[2])); out = sys.argv[3]
cor = pl.get("cor_gigante", ["#fff", "#a9e0f0", "#7cc4dc"]); sombra = pl.get("sombra", "")  # sombra: filtro CSS, para fundo claro
N = pl["total_quadros"]; D = (N - .5) / 30
CSS = '''*{margin:0;padding:0;box-sizing:border-box}html,body{width:1080px;height:1920px;overflow:hidden;background:transparent}
#root{position:relative;width:1080px;height:1920px;font-family:"Avenir Next","Montserrat","Segoe UI",sans-serif}
.l{position:absolute;left:0;width:1080px;text-align:center;white-space:nowrap;line-height:1;opacity:0}
.c{display:inline-block;white-space:pre}
.g{font-weight:800}.g .c{padding:.12em .12em;margin:-.12em -.145em;background:linear-gradient(180deg,#fff 18%,#a9e0f0 62%,#7cc4dc 88%);-webkit-background-clip:text;background-clip:text;color:transparent}
.p{font-weight:700;color:#fff;letter-spacing:-.02em}
.k{color:#fff;font-weight:600;letter-spacing:-.025em;text-shadow:0 3px 14px rgba(0,0,0,.55)}.k b{font-weight:800}'''
CSS = CSS.replace("#fff 18%,#a9e0f0 62%,#7cc4dc 88%", f"{cor[0]} 18%,{cor[1]} 62%,{cor[2]} 88%")
if sombra: CSS += f"\n.g,.p{{{{filter:{sombra}}}}}".replace("{{", "{").replace("}}", "}")
if pl.get("sombra_legenda"): CSS += "\n.k{text-shadow:" + pl["sombra_legenda"] + "}"
FONTE = os.path.join(os.environ.get("EDITOR_DE_REELS", os.path.join(os.path.expanduser("~"), ".editor-de-reels")), "fonte.ttf")
if os.path.exists(FONTE):  # Windows nao tem Avenir Next: usa a fonte baixada na instalacao
    CSS = '@font-face{font-family:"Reels";src:url("fonte.ttf");font-weight:100 900}\n' + CSS.replace('"Avenir Next"', '"Reels"')
    for k in ("tras", "frente"): os.makedirs(f"{out}/{k}", exist_ok=True); shutil.copy(FONTE, f"{out}/{k}/fonte.ttf")
def page(body, js):
    return f'''<!doctype html><html lang="pt-BR"><head><meta charset="UTF-8"/><meta name="viewport" content="width=1080, height=1920"/>
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script><style>{CSS}</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{D:.6f}" data-width="1080" data-height="1920">{body}</div>
<script>window.__timelines=window.__timelines||{{}};const tl=gsap.timeline({{paused:true}});
const E=(id,t,st,d,fx)=>{{tl.set(id,{{opacity:1}},t);tl.fromTo(id+" .c",fx,{{opacity:1,y:0,scale:1,filter:"blur(0px)",duration:d,stagger:st,ease:"expo.out",lazy:false}},t);}};
const X=(id,t,m)=>{{if(m=="sobe"){{tl.fromTo(id,{{y:0,opacity:1}},{{y:-260,opacity:0,duration:.2,ease:"power3.in",lazy:false,immediateRender:false}},t-.2);}}tl.set(id,{{opacity:0}},t);}};
{js}
window.__timelines["main"]=tl;</script></body></html>'''
def chars(t): return "".join(f'<span class="c">{html.escape(c)}</span>' for c in t)
body = js = ""
for g in pl["gigantes"]:
    for j, l in enumerate(g["linhas"]):
        i = f'{g["id"]}_{j}'; k = l.get("tipo", "g")
        body += f'<div id="{i}" class="l {k}" data-layout-allow-occlusion style="top:{l["y"]}px;font-size:{l["tam"]}px;margin-left:{l.get("dx",0)}px">{chars(l["t"])}</div>'
        st = min(.028, .2 / len(l["t"]))
        js += f'E("#{i}",{l["quando"]:.3f},{st:.4f},{.34 if k=="g" else .25},{{opacity:0,y:{40 if k=="g" else 14},scale:{1.18 if k=="g" else 1},filter:"blur({14 if k=="g" else 6}px)"}});X("#{i}",{g["fim"]:.3f},"{g["saida"]}");\n'
os.makedirs(f"{out}/tras", exist_ok=True); open(f"{out}/tras/index.html", "w", encoding="utf-8").write(page(body, js))
FR = set("a o e é de da do em um uma que eu se no na nos até ao sua minhas onde vai ter com sou gente".split())
body = js = ""; L = sorted(pl["legendas"])
for n, (a, b) in enumerate(L):
    ws = w[a:b + 1]; t0 = max(0, ws[0]["s"] - .04); t1 = min(ws[-1]["e"] + .22, D)
    if n + 1 < len(L): t1 = min(t1, w[L[n + 1][0]]["s"] - .04)
    for g in pl["gigantes"]:                          # legenda sai quando entra texto gigante depois dela
        if ws[-1]["s"] < g["ini"] < t1: t1 = max(g["ini"], ws[-1]["e"] - .05)
    fim_seg = pl.get('cortes_s', [])
    t1 = min([t1] + [c for c in fim_seg if ws[-1]['e'] - .12 <= c])  # legenda nunca atravessa corte
    y = [v for s, v in pl["y_legenda"] if s <= t0 + .05][-1]
    DS = set(pl.get("destaques", [])); CD = pl.get("cor_destaque", "#fff")
    txt = " ".join((f'<b style="color:{CD}">{chars(x["w"])}</b>' if a + j in DS else f'<b>{chars(x["w"])}</b>' if x["w"].lower().strip(",.!?") not in FR else chars(x["w"])) for j, x in enumerate(ws))
    body += f'<div id="k{n}" class="l k" style="top:{y}px;font-size:66px">{txt}</div>'
    nc = sum(len(x["w"]) for x in ws)
    js += f'E("#k{n}",{t0:.3f},{min(.014,.16/nc):.4f},.16,{{opacity:0,y:8,scale:1,filter:"blur(6px)"}});X("#k{n}",{t1:.3f},"corte");\n'
    print(f"k{n:02d} {t0:5.2f}-{t1:5.2f} {t1-t0:.2f}s  {' '.join(x['w'] for x in ws)}")
os.makedirs(f"{out}/frente", exist_ok=True); open(f"{out}/frente/index.html", "w", encoding="utf-8").write(page(body, js))
