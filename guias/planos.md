# Planos e comandos

Tempos em segundos do vídeo **já cortado**. `ER` e `PY` vêm de `~/.editor-de-reels/env.sh`. Caminhos sempre entre aspas.

## Corte
`segmentos.json`: `[[ini, fim], ...]` no tempo da base, cada um com 0,5 s ou mais.
`$PY "$ER/cortar.py" base.mp4 segmentos.json corte.mov palavras.json palavras_corte.json`

## Textos e legendas: `textos.json`
```json
{
  "total_quadros": 300,
  "cor_gigante": ["#FFFFFF", "#FFB48F", "#FF5A1F"],
  "sombra": "drop-shadow(0 4px 18px rgba(0,0,0,.35))",
  "gigantes": [
    {"id": "t01", "ini": 0.2, "fim": 2.1, "saida": "sobe", "impacto": true,
     "linhas": [
       {"t": "eu parei de", "tam": 84, "y": 330, "quando": 0.2, "tipo": "p"},
       {"t": "editar", "tam": 300, "y": 420, "quando": 0.6, "tipo": "g"}]}
  ],
  "legendas": [[4, 6], [7, 9]],
  "y_legenda": [[0, 1330]],
  "cortes_s": [3.4]
}
```
- `tipo`: `g` é a palavra gigante; `p`, a frase pequena. `saida`: `sobe` ou `corte`.
- `legendas`: primeiro e último índice em `palavras_corte.json`. Deixe de fora o que já está no texto gigante.
- `total_quadros`: número de quadros do corte (`ffprobe -count_frames`).
- Tamanhos: pequena 78 a 90; gigante 160 a 340; número até 420. Cabe em 940 px de largura.
- A cabeça cobre só a parte de baixo das letras. Meça o topo da cabeça antes de escolher `y`.
- Pelo menos uma linha `g` em cada bloco.

## Câmera: `camera.json`
```json
{"quadros": 300, "topo_cabeca_y": 560, "desvio_x": 0, "tela_topo": 670,
 "trechos": [{"ini": 0, "fim": 3.4, "de": 1.0, "ate": 1.05},
             {"ini": 3.4, "fim": 10, "de": 1.25, "ate": 1.3}]}
```
`topo_cabeca_y`: altura do topo da cabeça na gravação. `tela_topo`: onde ela deve ficar na tela. `desvio_x`: quanto o rosto está à esquerda do centro. Confira se a borda do vídeo não aparece; com a cabeça perto do topo, aproxime `tela_topo` de `topo_cabeca_y`.

## Ordem dos comandos (Mac)
No Windows, `windows.py montar _CLAUDE <sil_ini> <sil_fim> entrega.mp4` faz tudo isto.
```bash
source ~/.editor-de-reels/env.sh
$PY "$ER/textos.py" textos.json palavras_corte.json motion
for k in tras frente; do npx --yes hyperframes@0.10.34 render "motion/$k" --format png-sequence --fps 30 --workers 1 -o "motion/${k}_png" --quiet; done
mascara corte.mov mascara.mov
$PY "$ER/camera.py" camera.json quadros.json
mover corte.mov quadros.json video_mov.mov
mover mascara.mov quadros.json mascara_mov.mov
bash "$ER/compor.sh" video_mov.mov mascara_mov.mov motion/tras_png motion/frente_png montado.mp4
$PY "$ER/som.py" corte.mov textos.json mix.wav tmp base.mp4 <sil_ini> <sil_fim>
ffmpeg -i montado.mp4 -i mix.wav -map 0:v -map 1:a -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart -shortest entrega/nome_final_v01.mp4
folha entrega/nome_final_v01.mp4 folha.jpg 0.5 8 0 999
```
`<sil_ini> <sil_fim>`: trecho da base sem fala, com 0,3 s ou mais, usado como amostra do ruído. Crie `tmp` antes.

## Efeitos extras (opcional, em `textos.json`)
`"eventos": [{"t": 2.1, "tipo": "pop", "db": -14}]`. Tipos: `whoosh`, `sobe`, `impacto`, `pop`, `tic`, `brilho`. Só onde algo aparece na tela. `impacto: true` num bloco soma um grave: no máximo 3 por vídeo.

## Armadilhas já vistas
- Mãos rápidas e borradas podem sair mal no recorte: confira os quadros com gestos.
- Desfocar o fundo com a pessoa junto cria um halo escuro em volta dela.
- O mesmo movimento vai no vídeo e na máscara. Os textos ficam parados.
- Roupa clara: use contorno escuro desfocado na legenda (`"sombra_legenda"`, um `text-shadow` CSS), sem caixa.
- O Whisper troca nomes e às vezes engole frases. Confira sempre.
- Troca de cena (gravações diferentes): respiro de ~0,6 s e fusão curta, nunca corte seco na fala.
