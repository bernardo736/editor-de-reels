"""pausas.py <audio.wav 16k mono> <palavras.json> <saida.json> [min_pausa=0.35] : pausas pelos tempos das palavras + energia do audio,
frases (quebra em pontuacao ou pausa), nivel da voz (dB) e trechos com som mas sem palavra (o Whisper pode ter engolido)."""
import sys, json, numpy as np
from scipy.io import wavfile
sr, a = wavfile.read(sys.argv[1]); a = a.astype(np.float32) / 32768
W = json.load(open(sys.argv[2])); mn = float(sys.argv[4]) if len(sys.argv) > 4 else 0.35
hop = sr // 100  # janelas de 10 ms
rms = np.sqrt(np.convolve(a**2, np.ones(hop) / hop, "same")[::hop] + 1e-12); db = 20 * np.log10(rms)
fala = np.zeros(len(db), bool)
for w in W: fala[int(w["s"] * 100):int(w["e"] * 100) + 1] = True
voz = float(np.percentile(db[fala], 50)) if fala.any() else -40
piso = float(np.percentile(db, 10))
lim = piso + 0.35 * (voz - piso)  # limite relativo ao volume do arquivo
dur = len(a) / sr
pausas, frases, cur = [], [], []
pontos = [(0.0, W[0]["s"] if W else dur)] + [(W[i]["e"], W[i + 1]["s"]) for i in range(len(W) - 1)] + [(W[-1]["e"] if W else 0, dur)]
for i, (s, e) in enumerate(pontos):
    if e - s >= mn:
        seg = db[int(s * 100):int(e * 100)]
        pausas.append({"ini": round(s, 2), "fim": round(e, 2), "dur": round(e - s, 2), "silencio": bool(len(seg) and np.percentile(seg, 80) < lim)})
for i, w in enumerate(W):
    cur.append(w)
    gap = W[i + 1]["s"] - w["e"] if i + 1 < len(W) else 9
    if w["w"][-1:] in ".?!" or gap >= 0.6:
        frases.append({"ini": cur[0]["s"], "fim": cur[-1]["e"], "texto": " ".join(x["w"] for x in cur)}); cur = []
# som sem palavra: energia alta fora das palavras por > 0.6 s
sem, run = [], None
for k in range(len(db)):
    on = db[k] > lim and not fala[k]
    if on and run is None: run = k
    if (not on or k == len(db) - 1) and run is not None:
        if k - run >= 60: sem.append([round(run / 100, 2), round(k / 100, 2)])
        run = None
json.dump({"dur": round(dur, 2), "voz_db": round(voz, 1), "piso_db": round(piso, 1), "pausas": pausas, "frases": frases, "som_sem_palavra": sem},
          open(sys.argv[3], "w"), ensure_ascii=False, indent=1)
print(f"dur {dur:.1f}s voz {voz:.1f} dB piso {piso:.1f} dB | {len(frases)} frases, {len(pausas)} pausas, som sem palavra: {sem}")
for f in frases: print(f"  [{f['ini']:6.2f}-{f['fim']:6.2f}] {f['texto']}")
