"""som.py <corte.mov> <plano.json> <saida.wav> <pasta_tmp> <base.mp4> <sil_ini> <sil_fim> : limpa a voz, sintetiza efeitos (textos gigantes e, opcional, plano["eventos"]) e mixa em -14 LUFS"""
import sys, os, json, subprocess, re, numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, stft, istft
from scipy.ndimage import uniform_filter
src, plano, out, tmp = sys.argv[1:5]; R = 48000
def ff(*a): return subprocess.run(["ffmpeg","-hide_banner","-y",*a], capture_output=True, text=True, check=True).stderr
def lufs(f): return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", ff("-i",f,"-af","ebur128","-f","null","-"))[-1])
def nivel(f):
    r, x = wavfile.read(f); x = x.astype(float); x = x if x.ndim == 1 else x.mean(1); x /= 2147483648 if abs(x).max() > 40000 else 32768
    n = r // 50; e = [20*np.log10(np.sqrt(np.mean(x[i:i+n]**2)) + 1e-9) for i in range(0, len(x)-n, n)]
    return np.percentile(e, 4), np.percentile(e, 80)
raw, voz = f"{tmp}/raw.wav", f"{tmp}/voz.wav"
ff("-i",src,"-vn","-ac","1","-ar",str(R),"-c:a","pcm_s16le",raw)
# limpeza por perfil: aprende o ruido num trecho sem fala da gravacao original
base, s0, s1 = sys.argv[5], float(sys.argv[6]), float(sys.argv[7])
ff("-ss",str(s0),"-to",str(s1),"-i",base,"-vn","-ac","1","-ar",str(R),"-c:a","pcm_s16le",f"{tmp}/sil.wav")
rd = lambda f: wavfile.read(f)[1] / 32768
RED = float(os.environ.get('SOM_REDUCAO', 14)); FORCA = float(os.environ.get('SOM_FORCA', 1.6))  # mais alto = limpa mais
def limpa(y, pf, red=RED):
    _, _, Z = stft(y, R, nperseg=2048, noverlap=1536); P = uniform_filter(abs(Z)**2, (3, 5))
    g = np.clip(1 - FORCA*pf[:, None]/(P + 1e-14), 0, 1)**.5; g = np.maximum(uniform_filter(g, (3, 3)), 10**(-red/20))
    return istft(Z*g, R, nperseg=2048, noverlap=1536)[1][:len(y)]
_, _, N = stft(rd(f"{tmp}/sil.wav"), R, nperseg=2048, noverlap=1536); pf = (abs(N)**2).mean(1)
y = limpa(rd(raw), pf); sl = limpa(rd(f"{tmp}/sil.wav"), pf); db = lambda q: 20*np.log10(np.sqrt(np.mean(q**2)) + 1e-9)
print(f"ruido no silencio: {db(rd(f'{tmp}/sil.wav')):.1f} -> {db(sl):.1f} dB; fala+ruido: {db(rd(raw)):.1f} -> {db(y):.1f} dB")
# nivel de entrada igual para voz baixa ou alta: fala por volta de -23 dB
fala = np.percentile([db(y[i:i+R//50]) for i in range(0, len(y)-R//50, R//50)], 80); ganho = min(10**((-23 - fala)/20), .9/abs(y).max())
wavfile.write(f"{tmp}/limpa.wav", R, (np.clip(y*ganho, -1, 1)*32767).astype(np.int16))
ff("-i",f"{tmp}/limpa.wav","-af","highpass=f=85,equalizer=f=250:t=q:w=1:g=-1.5,equalizer=f=3500:t=q:w=1.2:g=1.5,acompressor=threshold=-22dB:ratio=2:attack=10:release=160","-c:a","pcm_s16le",voz)
for n, f in (("bruta",raw),("tratada",voz)): p, v = nivel(f); print(f"voz {n}: ruido {p:.1f} dB, fala {v:.1f} dB, distancia {v-p:.1f} dB, {lufs(f)} LUFS")
_, x = wavfile.read(voz); x = x / 32768; V = lufs(voz); rng = np.random.default_rng(7); fx = np.zeros_like(x)
def bp(y, a, b): return sosfilt(butter(2, [a, b], "bandpass", fs=R, output="sos"), y)
def whoosh(d=.5, pk=.6, f=(350, 3200)):
    n = int(d*R); t = np.linspace(0, 1, n); env = np.where(t < pk, (t/pk)**2.4, ((1-t)/(1-pk))**1.8); y = bp(rng.standard_normal(n), *f)*env; return y/abs(y).max(), pk*d
def impacto(d=.9):
    n = int(d*R); t = np.arange(n)/R; y = np.sin(2*np.pi*(46*t + 34*(1-np.exp(-t*16))/16))*np.exp(-t*5.5); return y/abs(y).max(), 0
def põe(y, pk, t, db):
    g = 10**((V+db)/20); i = int((t-pk)*R); j = max(i, 0); y = y[j-i:][:len(fx)-j]; fx[j:j+len(y)] += y*g
for k, g in enumerate(json.load(open(plano))["gigantes"]):
    b = [l for l in g["linhas"] if l.get("tipo") == "g"]
    for l in b:
        y, p = whoosh(.42 + .04*(k % 4), .6, (300 + 60*(k % 5), 2600 + 250*(k % 4))); põe(y, p, l["quando"] - .02, -15)
    if g.get("impacto"): y, p = impacto(); põe(y, p, b[-1]["quando"] + .02, -5)
# eventos livres: plano["eventos"] = [{t, tipo, db, f?, d?}]
# tipos: whoosh, sobe (whoosh que cresce ate o fim: sugado/abrir), impacto, pop (bolha curta, f=altura), tic (clique de check), brilho
def pop(f0=900):
    n = int(.12*R); t = np.arange(n)/R; fr = f0*(0.6 + 0.4*np.exp(-t*45)); y = np.sin(2*np.pi*np.cumsum(fr)/R)*np.exp(-t*38)
    y[:int(.004*R)] += rng.standard_normal(int(.004*R))*.3; return y/abs(y).max(), .004
def tic(f0=2400):
    n = int(.06*R); t = np.arange(n)/R; y = np.sin(2*np.pi*f0*t)*np.exp(-t*90) + bp(rng.standard_normal(n), 3000, 9000)*np.exp(-t*220)*.6
    return y/abs(y).max(), 0
def brilho(d=.7):
    n = int(d*R); t = np.arange(n)/R; y = sum(np.sin(2*np.pi*f*t + rng.uniform(0, 6))*np.exp(-t*(5 + k)) for k, f in enumerate([2093, 2637, 3136, 4186]))
    y *= np.minimum(1, t/.01); return y/abs(y).max(), .01
for e in json.load(open(plano)).get("eventos", []):
    tp = e["tipo"]
    if tp == "whoosh": y, p = whoosh(e.get("d", .45), .6, (e.get("f", 320), 2800))
    elif tp == "sobe": y, p = whoosh(e.get("d", .45), .92, (e.get("f", 300), 3400))
    elif tp == "impacto": y, p = impacto()
    elif tp == "pop": y, p = pop(e.get("f", 900))
    elif tp == "tic": y, p = tic(e.get("f", 2400))
    elif tp == "brilho": y, p = brilho()
    põe(y, p, e["t"], e["db"])
print("efeitos em relacao a voz, pico:", round(20*np.log10(abs(fx).max()/abs(x).max()), 1), "dB")
m = x + fx; m /= max(1, abs(m).max()/.98); wavfile.write(f"{tmp}/mix.wav", R, (m*32767).astype(np.int16))
j = json.loads(re.search(r"\{[^{}]*input_i[^{}]*\}", ff("-i",f"{tmp}/mix.wav","-af","loudnorm=I=-14:TP=-1.5:LRA=7:print_format=json","-f","null","-"), re.S).group())
ff("-i",f"{tmp}/mix.wav","-af",f"alimiter=limit=0.75:level=false,loudnorm=I=-14:TP=-1.5:LRA=7:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}","-ar",str(R),"-ac","2","-c:a","pcm_s16le",out)
print("final:", lufs(out), "LUFS")
