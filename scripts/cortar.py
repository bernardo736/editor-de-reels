"""cortar.py <base.mp4> <segmentos.json [[ini,fim],...]> <saida.mp4> <palavras.json> <palavras_corte.json>
Corta em quadros inteiros (30 fps), fade de audio de 1 quadro nas juncoes, e leva as palavras para o tempo do corte."""
import sys, json, subprocess, platform
ENC = ["h264_videotoolbox", "-b:v", "25M"] if platform.system() == "Darwin" else ["libx264", "-crf", "14", "-pix_fmt", "yuv420p"]
base, segf, out, pin, pout = sys.argv[1:6]
F = 30; q = lambda t: round(t * F)
seg = [(q(a), q(b)) for a, b in json.load(open(segf))]
f = []; n = len(seg)
for i, (a, b) in enumerate(seg):
    d = (b - a) / F
    assert d >= .5, "segmento curto"
    f.append(f"[0:v]trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS[v{i}]")
    f.append(f"[0:a]atrim={a/F:.6f}:{b/F:.6f},asetpts=PTS-STARTPTS,afade=t=in:d=0.033,afade=t=out:st={d-.033:.4f}:d=0.033[a{i}]")
f.append("".join(f"[v{i}][a{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[v][a]")
subprocess.run(["ffmpeg","-v","error","-y","-i",base,"-filter_complex",";".join(f),"-map","[v]","-map","[a]","-c:v",*ENC,"-r","30","-c:a","pcm_s16le",out], check=True)
w = json.load(open(pin)); r = []; t = 0
for i, (a, b) in enumerate(seg):
    for x in w:
        m = (x["s"] + x["e"]) / 2
        if a / F <= m < b / F: r.append({"w": x["w"], "s": round(max(x["s"], a/F) - a/F + t, 3), "e": round(min(x["e"], b/F) - a/F + t, 3), "seg": i})
    print(f"s{i+1:03d} {t:6.2f}-{t+(b-a)/F:6.2f}  {' '.join(y['w'] for y in r if y['seg']==i)}"); t += (b - a) / F
if len(r) != len(w): print("ATENCAO: palavras fora do corte", len(w) - len(r))
json.dump(r, open(pout, "w"), ensure_ascii=False, indent=0); print(f"total {t:.2f}s")
