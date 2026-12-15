"""camera.py <plano_camera.json> <saida.json> : zoom por quadro (30 fps), no formato que o mover le
plano: {quadros, topo_cabeca_y, desvio_x, trechos:[{ini,fim,de,ate, rampas:[{ini,dur,soma}]}]}
de/ate = aproximacao lenta; rampa = movimento suave somado ao zoom (soma negativa abre). O topo da cabeca fica parado na tela."""
import sys, json
p = json.load(open(sys.argv[1])); F = 30
def s5(u): u = min(max(u, 0), 1); return u*u*u*(u*(6*u - 15) + 10)
out = []
for i in range(p["quadros"]):
    t = i / F; k = next((x for x in p["trechos"] if t < x["fim"]), p["trechos"][-1])
    z = k["de"] + (k["ate"] - k["de"]) * (t - k["ini"]) / (k["fim"] - k["ini"])
    z = max(1, z + sum(r["soma"] * s5((t - r["ini"]) / r["dur"]) for r in k.get("rampas", [])))
    y = k.get("topo", p.get("topo_cabeca_y"));
    if "pontos" in k:  # cabeca que se move: [[t, topo], ...] com passagem suave
        q = k["pontos"]; j = max([n for n, v in enumerate(q) if v[0] <= t] or [0]); A, B = q[j], q[min(j+1, len(q)-1)]
        y = A[1] + (B[1]-A[1]) * s5((t-A[0]) / max(B[0]-A[0], 1e-6))
    T = p.get("tela_topo", 670)  # T = altura da cabeca na tela
    out.append([z, 540 - p["desvio_x"] * min(1, (z - 1) / .25), y + (960 - T) / z])
json.dump(out, open(sys.argv[2], "w")); print(len(out), "quadros, zoom", round(min(o[0] for o in out), 3), "a", round(max(o[0] for o in out), 3))
