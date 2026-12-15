"""windows.py <comando> ... : as etapas que no Mac usam ferramentas da Apple, em Python puro (Windows; tambem roda em Linux e Mac).
Rodar sempre com:  python -X utf8 windows.py <comando>

  base <original> <saida.mp4>                          1080x1920, 30 fps, HDR para cor normal
  wav <video> <saida.wav>                              audio 16 kHz mono para a transcricao
  transcrever | pausas | cortar  <argumentos>          chama o script de mesmo nome
  mascara <video> <saida.mkv>                          recorte da pessoa (cinza)
  mover <video> <quadros.json> <saida.mkv>             zoom, posicao e giro por quadro
  compor <video> <mascara> <tras_png|-> <frente_png|-> <saida.mkv>
  folha <video> <saida.jpg> <intervalo> <colunas> <ini> <fim>
  montar <pasta> <sil_ini> <sil_fim> <saida.mp4>       tudo, a partir de base.mp4, corte.mov, palavras_corte.json, textos.json e camera.json"""
import sys, os, json, shutil, subprocess
AQUI = os.path.dirname(os.path.abspath(__file__))
CASA = os.environ.get("EDITOR_DE_REELS", os.path.join(os.path.expanduser("~"), ".editor-de-reels"))
HF = "hyperframes@0.10.34"; W, H, F = 1080, 1920, 30
X264 = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]

def exe(n):
    p = shutil.which(n)
    if not p: sys.exit(f"ERRO: {n} nao encontrado. Rode o instalar.ps1 -Checar.")
    return p
def ff(*a): subprocess.run([exe("ffmpeg"), "-v", "error", "-y", *map(str, a)], check=True)
def script(n, *a):
    if subprocess.run([sys.executable, "-X", "utf8", os.path.join(AQUI, n + ".py"), *map(str, a)]).returncode: sys.exit(f"ERRO na etapa {n}")
def info(v, campos):
    r = subprocess.run([exe("ffprobe"), "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=" + campos, "-of", "json", v], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)["streams"][0]

def ler(v, w=W, h=H, pix="bgr24"):
    """quadros do video como matrizes"""
    import numpy as np
    c = 1 if pix == "gray" else 3; n = w * h * c
    p = subprocess.Popen([exe("ffmpeg"), "-v", "error", "-i", v, "-vf", f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", pix, "-"], stdout=subprocess.PIPE)
    while True:
        b = p.stdout.read(n)
        if len(b) < n: break
        yield np.frombuffer(b, np.uint8).reshape((h, w, c) if c == 3 else (h, w))
    p.stdout.close()
    if p.wait(): sys.exit("ERRO ao ler " + v)
def gravar(saida, pix="bgr24"):
    if pix == "bgr24": e = ["-vf", "scale=out_color_matrix=bt709:out_range=tv", *X264]
    else: e = ["-c:v", "ffv1", "-pix_fmt", "gray"]
    return subprocess.Popen([exe("ffmpeg"), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", pix, "-s", f"{W}x{H}", "-r", str(F), "-i", "-", *e, saida], stdin=subprocess.PIPE)
def fechar(p):
    p.stdin.close()
    if p.wait(): sys.exit("ERRO ao gravar o video")

def base(src, out):
    t = info(src, "color_transfer").get("color_transfer", "")
    enq = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={F}"
    if t in ("arib-std-b67", "smpte2084"):
        print("HDR: convertendo para cor normal. Confira a pele na folha de quadros.")
        enq = f"zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=mobius:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p,{enq}"
    ff("-i", src, "-vf", enq, *X264, "-c:a", "aac", "-b:a", "256k", "-ar", "48000", out)

def guiado(g, p, r, eps):
    """filtro guiado: ajusta a borda do recorte as bordas reais da imagem"""
    import cv2
    m = lambda x: cv2.boxFilter(x, -1, (r, r))
    mg, mp = m(g), m(p); a = (m(g * p) - mg * mp) / (m(g * g) - mg * mg + eps); b = mp - a * mg
    return m(a) * g + m(b)

def mascara(video, out):
    import cv2, numpy as np, mediapipe as mp
    from mediapipe.tasks import python as t; from mediapipe.tasks.python import vision
    op = vision.ImageSegmenterOptions(base_options=t.BaseOptions(model_asset_buffer=open(os.path.join(CASA, "recorte.tflite"), "rb").read()), output_confidence_masks=True)
    w, h = W // 2, H // 2; esc = gravar(out, "gray"); n = 0; ant = None
    with vision.ImageSegmenter.create_from_options(op) as s:
        def seg(im):
            r = s.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(im))).confidence_masks
            return 1 - np.squeeze(r[0].numpy_view()).astype(np.float32)  # classe 0 = fundo
        for q in ler(video, w, h):
            im = cv2.cvtColor(q, cv2.COLOR_BGR2RGB); m = seg(im).copy()
            ys = np.where((m > .5).sum(1) > w * .04)[0]
            if len(ys):  # segunda passada, so cabeca e ombros, com mais detalhe
                y0 = int(np.clip(ys[0] - h * .06, 0, h - w)); r = seg(im[y0:y0 + w])
                p = np.clip((w - np.arange(w)) / (w * .2), 0, 1).astype(np.float32)[:, None]
                if y0 > 0: p *= np.clip(np.arange(w) / (h * .03), 0, 1).astype(np.float32)[:, None]
                m[y0:y0 + w] = m[y0:y0 + w] * (1 - p) + r * p
            g = cv2.cvtColor(q, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
            m = np.clip((guiado(g, m, 13, 4e-4) - .25) / .5, 0, 1)
            if ant is not None:  # tira o tremor da borda so onde quase nada mudou
                k = np.clip(1 - abs(m - ant) * 4, 0, 1) * .5; m = m * (1 - k) + ant * k
            ant = m; esc.stdin.write((cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR) * 255).astype(np.uint8).tobytes()); n += 1
    fechar(esc); print("mascara:", n, "quadros")

def mover(video, cam, out):
    import cv2
    C = json.load(open(cam, encoding="utf-8")); cinza = info(video, "pix_fmt")["pix_fmt"].startswith("gray"); pix = "gray" if cinza else "bgr24"
    esc = gravar(out, pix); n = 0
    for q in ler(video, pix=pix):
        c = C[min(n, len(C) - 1)]; M = cv2.getRotationMatrix2D((c[1], c[2]), c[3] if len(c) > 3 else 0, c[0]); M[0, 2] += W / 2 - c[1]; M[1, 2] += H / 2 - c[2]
        esc.stdin.write(cv2.warpAffine(q, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).tobytes()); n += 1
    fechar(esc); print("mover:", n, "quadros")

def compor(v, m, tras, frente, out):
    e = ["-i", v, "-i", m]; fc = "[1:v]format=gray,gblur=sigma=1.2[m];[0:v]split[bg][p];[p][m]alphamerge[pp];"; b = "[bg]"; n = 2
    if tras != "-": e += ["-framerate", F, "-i", os.path.join(tras, "frame_%06d.png")]; fc += f"{b}[{n}:v]overlay=format=auto[t];"; b = "[t]"; n += 1
    fc += f"{b}[pp]overlay=format=auto[b]"; b = "[b]"
    if frente != "-": e += ["-framerate", F, "-i", os.path.join(frente, "frame_%06d.png")]; fc += f";[b][{n}:v]overlay=format=auto[o]"; b = "[o]"
    ff(*e, "-filter_complex", fc, "-map", b, *X264, "-r", F, "-shortest", out)

def folha(v, out, passo, cols, ini, fim):
    import cv2, numpy as np
    passo, cols, ini, fim = float(passo), int(cols), float(ini), float(fim); alvo = ini; T = []
    for i, q in enumerate(ler(v, 216, 384)):
        t = i / F
        if t >= fim: break
        if t + 1e-6 >= alvo:
            q = q.copy(); cv2.rectangle(q, (0, 0), (64, 24), (0, 0, 0), -1); cv2.putText(q, f"{t:.1f}s", (4, 18), cv2.FONT_HERSHEY_SIMPLEX, .55, (0, 255, 255), 2); T.append(q); alvo += passo
    while len(T) % cols: T.append(np.full((384, 216, 3), 255, np.uint8))
    ok, b = cv2.imencode(".jpg", np.vstack([np.hstack(T[i:i + cols]) for i in range(0, len(T), cols)]), [cv2.IMWRITE_JPEG_QUALITY, 80])
    open(out, "wb").write(b.tobytes())  # imwrite falha com acento no caminho no Windows

def montar(pasta, s0, s1, out):
    out = os.path.abspath(out); os.chdir(pasta); os.makedirs("tmp", exist_ok=True); os.makedirs(os.path.dirname(out), exist_ok=True)
    script("textos", "textos.json", "palavras_corte.json", "motion")
    for k in ("tras", "frente"):
        shutil.rmtree(f"motion/{k}_png", ignore_errors=True)
        subprocess.run([exe("npx"), "--yes", HF, "render", f"motion/{k}", "--format", "png-sequence", "--fps", str(F), "--workers", "1", "-o", f"motion/{k}_png", "--quiet"], check=True,
                       env={**os.environ, "HYPERFRAMES_NO_TELEMETRY": "1", "DO_NOT_TRACK": "1"})
    mascara("corte.mov", "mascara.mkv"); script("camera", "camera.json", "quadros.json")
    mover("corte.mov", "quadros.json", "video_mov.mkv"); mover("mascara.mkv", "quadros.json", "mascara_mov.mkv")
    compor("video_mov.mkv", "mascara_mov.mkv", "motion/tras_png", "motion/frente_png", "montado.mkv")
    script("som", "corte.mov", "textos.json", "mix.wav", "tmp", "base.mp4", s0, s1)
    ff("-i", "montado.mkv", "-i", "mix.wav", "-map", "0:v", "-map", "1:a", *X264[:2], "-preset", "slow", "-crf", "18", *X264[6:], "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", out)
    folha(out, "folha.jpg", .5, 8, 0, 999); print("pronto:", out)

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"): print(__doc__); sys.exit()
    c, a = sys.argv[1], sys.argv[2:]
    if c in ("transcrever", "pausas", "cortar"): script(c, *a)
    elif c == "wav": ff("-i", a[0], "-ac", 1, "-ar", 16000, a[1])
    else: {"base": base, "mascara": mascara, "mover": mover, "compor": compor, "folha": folha, "montar": montar}[c](*a)
