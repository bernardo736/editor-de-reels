"""transcrever.py <audio.wav> <saida.json> [grafia.json] [idioma=pt] -> palavras [{w,s,e}] com grafia corrigida
Mac com chip Apple: mlx-whisper. Outros computadores: faster-whisper."""
import sys, json, platform, os
src, dst = sys.argv[1:3]; lang = sys.argv[4] if len(sys.argv) > 4 else "pt"
g = json.load(open(sys.argv[3], encoding="utf-8")) if len(sys.argv) > 3 and sys.argv[3] != "-" else {}
if platform.system() == "Darwin" and platform.machine() == "arm64" and not os.environ.get("EDITOR_FASTER"):
    import mlx_whisper
    r = mlx_whisper.transcribe(src, path_or_hf_repo="mlx-community/whisper-large-v3-turbo", language=lang, word_timestamps=True, condition_on_previous_text=False)
    ws = [(w["word"], w["start"], w["end"]) for s in r["segments"] for w in s["words"]]
else:
    import numpy as np
    from scipy.io import wavfile
    from faster_whisper import WhisperModel
    sr, au = wavfile.read(src); assert sr == 16000 and au.ndim == 1 and au.dtype == np.int16, "use WAV 16 kHz mono"
    au = au.astype(np.float32) / 32768  # direto na memoria: a leitura por PyAV quebra em algumas versoes
    seg, _ = WhisperModel(os.environ.get("EDITOR_WHISPER", "large-v3-turbo"), device="cpu", compute_type="int8").transcribe(au, language=lang, word_timestamps=True, condition_on_previous_text=False)
    ws = [(w.word, w.start, w.end) for s in seg for w in s.words]
out = []
for t, a, b in ws:
    t = t.strip()
    for x, y in g.items(): t = t.replace(x, y)
    out.append({"w": t, "s": round(float(a), 3), "e": round(float(b), 3)})
json.dump(out, open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print(" ".join(x["w"] for x in out))
