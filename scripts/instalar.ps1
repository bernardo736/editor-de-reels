# instalar.ps1 [-Checar] : prepara a pasta de ferramentas (~\.editor-de-reels) no Windows 10/11.
# -Checar so mostra o que existe e o que falta, sem instalar nada. (Arquivo sem acentos de proposito.)
param([switch]$Checar)
$ErrorActionPreference = "Stop"
$H = Join-Path $HOME ".editor-de-reels"
function Caminho { $env:Path = [Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [Environment]::GetEnvironmentVariable("Path","User") + ";" + $env:Path }
function AcharPython {
  foreach ($v in "3.12","3.11","3.10") {
    try { $p = & py "-$v" -c "import sys; print(sys.executable)" 2>$null; if ($LASTEXITCODE -eq 0 -and $p) { return "$p".Trim() } } catch {}
  }
  try { $p = & python -c "import sys; print(sys.executable if (3,10) <= sys.version_info[:2] <= (3,12) else '')" 2>$null; if ($LASTEXITCODE -eq 0 -and $p) { return "$p".Trim() } } catch {}
  return $null
}
Caminho
$falta = 0
$py = AcharPython
if ($py) { "ok     Python ($py)" } else { "FALTA  Python 3.12:  winget install -e --id Python.Python.3.12"; $falta = 1 }
foreach ($x in @(@("ffmpeg","FFmpeg","Gyan.FFmpeg"), @("ffprobe","FFprobe","Gyan.FFmpeg"), @("npx","Node.js","OpenJS.NodeJS.LTS"))) {
  if (Get-Command $x[0] -ErrorAction SilentlyContinue) { "ok     $($x[1])" } else { "FALTA  $($x[1]):  winget install -e --id $($x[2])"; $falta = 1 }
}
"espaco livre: {0:N0} GB (recomendado: 10 GB)" -f ((Get-Item $HOME).PSDrive.Free / 1GB)
if ($Checar) { exit $falta }
if ($falta) { "Instale o que falta, feche e abra o Claude Code, e rode de novo."; exit 1 }
New-Item -ItemType Directory -Force $H | Out-Null
$vpy = Join-Path $H "venv\Scripts\python.exe"
if (-not (Test-Path $vpy)) { & $py -m venv (Join-Path $H "venv"); if ($LASTEXITCODE) { throw "erro ao criar o ambiente Python" } }
& $vpy -m pip install -q --disable-pip-version-check faster-whisper==1.2.1 mediapipe==1.4.0 numpy==2.5.5 opencv-python-headless==5.1.0.95 scipy==1.18.1
if ($LASTEXITCODE) { throw "erro ao instalar as bibliotecas" }
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$ProgressPreference = "SilentlyContinue"
$arqs = @{
  "recorte.tflite" = "https://storage.googleapis.com/mediapipe-models/image_segmenter/selfie_multiclass_256x256/float32/latest/selfie_multiclass_256x256.tflite"
  "fonte.ttf" = "https://raw.githubusercontent.com/google/fonts/main/ofl/montserrat/Montserrat%5Bwght%5D.ttf"
}
foreach ($n in $arqs.Keys) { $d = Join-Path $H $n; if (-not (Test-Path $d)) { Invoke-WebRequest -UseBasicParsing $arqs[$n] -OutFile "$d.tmp"; Move-Item "$d.tmp" $d } }
& $vpy -X utf8 -c "import cv2, mediapipe, scipy, faster_whisper; from mediapipe.tasks.python import vision; print('bibliotecas ok')"
if ($LASTEXITCODE) { throw "as bibliotecas nao abriram" }
"Pronto: $H"
exit 0
