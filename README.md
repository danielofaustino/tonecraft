# ToneCraft

**Timbres, gravação e vídeo com a Hotone Ampero II Stage, no Linux.** Gratuito e de código aberto (**GPL-3.0**), feito por um
guitarrista para facilitar a vida de quem usa a Ampero II Stage na saga dos timbres.

O app funciona em **português e inglês**. *The app runs in English too: see [Command line and status](#command-line-formerly-guitarreel)
below, or the [English page](https://tonecraft.pages.dev/en/).*

> Projeto independente: não é afiliado, patrocinado nem aprovado pela Hotone nem pelo TONE3000.
> "Hotone" e "Ampero" são marcas dos seus donos. Use por sua conta e risco e faça um backup oficial antes.

## Comece pelo que você quer fazer

![Tela inicial](docs/img/inicio.png)

Nada precisa ser feito em sequência. Cada caminho começa e termina sozinho:

- **Ajustar um patch:** abra qualquer um dos 300 patches, ou o que está tocando agora, gire os knobs ouvindo e salve.
- **Clonar o som de um vídeo:** escolha a música e o trecho; o timbre abre montado para você ajustar.
- **Montar do zero:** comece de um limpo, crunch, drive ou da sala vazia, e salve num slot vazio.
- **Gravar um vídeo tocando:** usa o som que já está na pedaleira, seja qual for.

Os três primeiros acabam na mesma tela, a **Sala de timbre**.

## O que ele faz

- **Criar um timbre a partir de uma música:** busque no YouTube ou use um arquivo, escolha o trecho do solo, e o ToneCraft
  separa a guitarra (Demucs), mede ganho, eco, reverb e equilíbrio de frequências, e monta um plano para a Ampero: amp da
  Hotone ou um modelo **NAM A2**, caixa ou IR, EQ, delay e reverb. Cada escolha vem com o motivo e uma confiança (0–1).
- **Ouvir na pedaleira sem salvar**, ajustar nos knobs da tela e, só quando você pedir, salvar o patch (com backup antes
  e conferência depois).
- **Editar os patches da pedaleira** (novo): abre, mostra o que muda em cada cena e salva só as diferenças, mantendo cenas, footswitches e MIDI.
- **Sala de timbre** (novo): amp, caixa e pedais em tela cheia, como se você estivesse na frente da caixa.
- **Dar acabamento** (novo): depois do clone, sugere gate, compressor, cortes e o que mais completa o timbre.
- **Ajuste fino** (novo): diga o que falta no som e o ToneCraft gira os knobs medindo o resultado.
- **Aproximar da gravação por reamp:** você toca uns segundos na hora, o ToneCraft repete isso pela Ampero e escolhe caixa/IR, EQ e o NAM mais parecido.
- **Gravar guitarra + backing + câmera** em sincronia e gerar o vídeo vertical (Reels, Shorts, TikTok).
- **Pedaleira:** tela NAM (envia .nam A2 direto do Linux), IR e Sound Clone, os 300 patches, informações da unidade,
  backup completo e integração com o **TONE3000** para baixar NAM e IR.
- **Guitarras:** escolha o tipo da sua guitarra pelos desenhos; o ToneCraft usa os captadores para sugerir a posição.
- **Aprender:** lições curtas de timbragem na Ampero para palco e gravação, com números medidos em uma unidade real.

## Sala de timbre

![Sala de timbre em uso](docs/img/sala.gif)

A corrente inteira na sua frente, na ordem do sinal, com equipamentos desenhados para os 586 modelos da Ampero.

- **Clique num equipamento** e ele cresce, com knobs de verdade: arraste (Shift = fino), use a roda do mouse ou clique no número
  para digitar. Duplo clique volta ao padrão.
- **Monte a corrente:** arraste para mudar a ordem (o pedal segue a mão e os outros abrem espaço), pise no footswitch para desligar, use **+** para adicionar e busque pelo nome do
  equipamento real ("Tube Screamer", "AC30"). O medidor mostra se cabe no DSP.
- **A/B honesto:** duas versões do mesmo timbre, com **Igualar volume** para a mais alta não ganhar só por ser mais alta
  (automático quando há um NAM na corrente). Desfazer e refazer em cada versão.
- **Delay em notas:** colcheia pontuada, tercina e outras, a partir do BPM digitado, do Tap ou medido na música.
- **NAM sem surpresa:** mostra se a captura é calibrada, se já tem caixa, e nivela o volume entre os NAM.

| A corrente | De perto: delay em notas |
|---|---|
| ![Sala de timbre](docs/img/sala.png) | ![Delay de perto](docs/img/perto.png) |

Atalhos: `←` `→` troca de equipamento, `Espaço` liga/desliga, `A` e `B` comparam, `T` marca o tempo, `O` abre outro timbre, `Ctrl+Z` desfaz, `Esc` volta.

### Editar um patch que já está na pedaleira

| O patch aberto, com os valores de cada cena | Salvar: o que muda, e onde |
|---|---|
| ![Patch na Sala](docs/img/patch-na-sala.png) | ![Salvar na pedaleira](docs/img/gravar-patch.png) |

- O ToneCraft manda **só o que você mudou**. Cenas, footswitches, pedal de expressão, MIDI e andamento continuam no patch.
- Atualize o próprio patch, salve uma cópia num slot vazio ou salve por cima de outro (com confirmação). O conteúdo anterior do
  slot vai para `backups/`, e o resultado é lido de volta e conferido.
- **Cenas:** a Ampero só aceita edição pela cena 1. Ao salvar, as cenas que tinham o mesmo ajuste da cena 1 mudam junto; as que
  têm ajuste próprio ficam como estavam, e a tela diz quais são antes de salvar.
- **Pedal de expressão:** o volume que está no pedal aparece com o valor salvo no patch, e a posição do pedal nunca é gravada.
- **Favoritos:** a estrela de cada patch leva ele para o filtro Favoritos. Fica no computador (`config.json`) e vale para o slot.
- Com a pedaleira desligada, os patches abrem pelo último backup completo e os ajustes ficam guardados no computador.

## Dar acabamento

![Dar acabamento](docs/img/acabamento.png)

A gravação não mostra tudo: ninguém ouve um noise gate num solo. Depois do clone, este painel sugere o que um patch pronto costuma ter,
com o motivo, o lugar na corrente e o DSP de cada item.

- **Recomendados:** cortes de grave e agudo na caixa; noise gate quando há ganho; compressor leve no som limpo. **Opcionais:** reverb curto, boost de solo e o que depende de gosto.
- São pontos de partida usuais, não medidas da música. Entram na outra versão (A ou B), e a atual fica como estava.
- **O gate é medido na sua guitarra.** Uma calibração de uns 2 minutos (uma vez só) descobre em que ponto o gate fecha, e você toca 15 segundos para
  o ToneCraft saber onde termina o ruído e começa o som. Se os dois estiverem perto demais, ele não põe o gate e diz por quê.

## Ajuste fino

![Ajuste fino](docs/img/ajuste.png)

Escolha em palavras: **mais escuro**, **menos embolado**, **aparece na banda**, **menos áspero**, **mais saturado**… ou peça para
**chegar mais perto da gravação**. O ToneCraft toca o seu sinal seco pela pedaleira, mede quanto cada knob muda o som *dentro da sua
corrente*, calcula o ajuste, mede de novo e fica com a melhor leitura.

- O resultado vai para a outra versão (A ou B), e a atual fica como estava. **Nada é salvo na pedaleira.**
- Mostra o que você pediu, o que conseguiu e quais knobs mudaram. Se a corrente não alcança o pedido, ele diz.
- Para chegar mais perto da gravação, ele pede para você tocar na hora: 3 segundos parado e 12 tocando, só o som da guitarra.
- Não mexe em microfone, delay, reverb, modulação nem wah.

## Outras telas

| **Clonar de um vídeo** | **NAM** com recomendações |
|---|---|
| ![Clonar](docs/img/clonar.png) | ![NAM](docs/img/nam.png) |
| **Patches** (os 300, com os blocos de cada um) | **Ampero II Stage** (painel virtual, DSP medido) |
| ![Patches](docs/img/patches.png) | ![Ampero II Stage](docs/img/info.png) |
| **Guitarras** (escolha pelo desenho) | **Aprender** (timbragem para palco e gravação) |
| ![Guitarras](docs/img/guitarra.png) | ![Aprender](docs/img/aprender.png) |

A escolha do tipo de guitarra:

![Tipos de guitarra](docs/img/gtype.gif)

## Instalar (Ubuntu 24.04 ou mais novo)

    sudo apt install git python3-pip ffmpeg pipewire-bin alsa-utils nodejs cmake g++ chromium-browser   # ou o Google Chrome
    git clone https://github.com/danielofaustino/tonecraft.git && cd tonecraft
    ./setup.sh                 # cria .venv com as dependências Python (nada fora da pasta, sem sudo)
    ./install-desktop.sh       # coloca o ToneCraft no menu de aplicativos
    ./tonecraft                # abre o app numa janela própria (sobe o servidor local em 127.0.0.1)

Ligue a Ampero pelo USB-C (firmware **V1.7.0**). Em **Configurações**, confira a pedaleira (USB, MIDI, áudio) e escolha a
webcam. Feche o app da Hotone no celular (Bluetooth) enquanto usa o ToneCraft.

**Idioma:** na primeira vez, o app segue o idioma do navegador (português ou, para os outros, inglês). Para trocar, use
**Configurações → Idioma · Language**. Os timbres, os patches e as medições continuam iguais.

**TONE3000 (opcional):** cada usuário cria a sua chave grátis em tone3000.com → Settings → API Keys e cola a chave
**publicável** (`t3k_pub_…`) em Configurações. A sessão fica só no seu computador.

## Estado

Testado com uma Ampero II Stage (firmware V1.7.0) no Ubuntu: envio de NAM, IR e Sound Clone pelo Linux, gravação de
patches com conferência, medição de caixas/IR e dos NAM por reamp, DSP medido (1 NAM = 78%). Resultados de semelhança
em `docs/resultados-2026-12-03.md`; fatos e limites da pedaleira em `docs/device.md`. Windows ainda não (o áudio usa PipeWire).

**Ainda não testados na pedaleira real:** o painel Dar acabamento, a calibração do noise gate e a gravação na hora. Passaram nos testes
com uma pedaleira simulada. A Sala de timbre ao vivo, o Ajuste fino e a edição de patches já rodaram na Ampero (16/12/2026). No primeiro
uso, grave uma cópia num slot vazio em vez de atualizar o original.

## Command line (formerly "guitarreel")


    ./setup.sh
    ./guitarreel-ui                      # local web app (127.0.0.1): YouTube search, live 9:16 preview, record, mix, patch
    ./guitarreel doctor                  # checks pedal, webcam, disk
    ./guitarreel track FILE_or_URL       # backing -> tracks/*.wav (use audio you have the right to use)
    ./guitarreel rec tracks/X.wav        # 8 pedal channels + backing + webcam
    ./guitarreel play OUT_DIR            # guitar only, 3 s still + 12 s playing: what match/search/tune and the gate measure
    ./guitarreel render --layout crop    # or: blur, rot-cw, rot-ccw
    ./guitarreel stems                   # aligned wavs for Ardour; then: render --mix mix.wav
    ./guitarreel calibrate               # round-trip latency (cable FX SEND -> RETURN)

    ./guitartone analyze FILE_or_URL --start 30 --end 75
    ./guitartone backup                                      # reads all 300 patches (it selects each one)
    ./guitartone apply tones/X/plan.json A58-3 NAME          # dry run
    ./guitartone apply tones/X/plan.json A58-3 NAME --write  # writes

    ./guitartone cabs                                        # measures every CAB/IR once (~4 min, edit buffer only, nothing saved)
    ./guitartone match tones/X/plan.json --take takes/T      # picks CAB or IR + EQ by re-amping your dry take

    ./guitartone tune tones/X/plan.json --goal brilho=-1 --goal corpo=1 --take takes/T   # fine tuning by words, measured in the chain
    ./guitartone tune tones/X/plan.json --ref --take takes/T                             # ... or towards the recording (--write updates the plan)

    ./guitartone gate-cal                                    # once: where each noise gate closes (~2 min, edit buffer only, nothing saved)

    ./guitartone device                                      # Phase 0 checks: firmware, loaded NAM/IR, USB rate (docs/device.md)
    ./guitartone analyze FILE --strategy nam                 # NAM A2 model loaded on the pedal + cab/IR + Ampero FX
    ./guitartone nam-slot tones/X/plan.json 5                # point the plan's NAM block at NAM Slot 5
    ./guitartone search tones/X/plan.json --take takes/T --nam   # loaded NAM models compete with Hotone amps by reamp
    ./guitartone ir tones/X/plan.json                        # custom IR (44.1 kHz/2048/24-bit) = matched cab + EQ + residual
    ./guitartone ir-upload tones/X/custom_ir_44.1k_2048_24b.wav 7          # dry run; --write sends to an EMPTY User IR
    ./guitartone nam-upload model.nam 12 --name NAME         # converts a NAM A2 file; --write sends to an EMPTY NAM Slot

Firmware 1.7.0 adds a native NAM module (A2 models only, ~78% DSP for one model). Plans carry a DSP estimate
(`plan.dsp`) and drop optional blocks (EQ first) when it would not fit. We cannot train a NAM model from a recording
(there is no DI): `--strategy nam` picks the closest loaded capture by amp family, and the IR/EQ/effects correct around it.
`.nam` A2 files are converted and sent straight from Linux (`nam-upload`, or the NAM screen); the official editor also works.
Every estimate in `plan.json` carries a confidence (0..1). Device facts and what is still unmeasured: [docs/device.md](docs/device.md).

Reamp notes: PipeWire varies playback speed for ~12 s after a stream starts (so we warm up and average power);
USB OUT 3/4 reaches the chain 20 dB hotter than the guitar input does on USB 7. `cabs` refuses to save if a re-measure
differs by more than 1.5 dB. Distance compares tonal balance only (100 Hz-6 kHz). Guitar profiles live in `guitars.json`.

## Status (2026-12-15, one pedal, firmware V1.7.0, Ubuntu 26.04)

| Part | Status |
|---|---|
| Patch write over USB on Linux | one patch written, read back and compared (models + knobs + name); 8 other patches re-read byte-identical |
| Full read of 300 patches | works, size and index validated |
| Capture, A/V sync, render | one real 20 s take (guitar + browser backing + webcam); both guide tracks agree within 1 ms; lip/hand sync not judged by eye |
| Web UI | download, record with live preview, cancel, render and patch dry run driven by a scripted Chrome; patch write and calibrate not exercised from the UI; Firefox not tested |
| `calibrate` (guitar vs backing latency) | not tested |
| Gain / delay estimator | validated on synthetic guitar only (`tests/validate_estimator.py`); one real song run, not judged by ear |
| NAM strategy, DSP budget, custom IR | synthetic tests only (`tests/validate_effects.py`); DSP costs other than NAM are partly measured |
| IR, Sound Clone and NAM upload from Linux | one of each written to empty slots and played on the pedal (2026-12-03) |
| Tone room: live A/B, bypass, block changes | run on the pedal (2026-12-16): one knob or bypass about 0.7 s from the command line; returning to the original is exact. The owner played through it and reported it working |
| Open, edit and rewrite an existing patch (`patch-open`, `apply --update`) | run on the pedal (2026-12-16) with a factory patch that uses scenes: copy to an empty slot, update of that copy, original byte-identical. Opening, live edits and saving a copy also done from the UI |
| Fine tuning (`tune`) | one run on the pedal (2026-12-16): measurement noise 0.01, distance to the request cut from 4.0 to 2.0, stopped there because several knobs hit the allowed range |
| English interface | every screen opened in both languages with the simulated pedal; **not used with the real pedal yet** |
| Finishing suggestions, gate calibration (`gate-cal`), recording on the spot (`play`) | simulated pedal only (tests and UI); **not run on the real pedal yet** |

It does **not** recover the exact effect chain: it estimates gain class, delay and reverb tail, and suggests amp (or a loaded NAM model) and cab.
Modulation, wah and microphone are not estimated; cab/IR and EQ are matched by re-amping your own take.

## Things we measured that you may need

- PipeWire's "Surround 7.1" profile reorders the pedal's channels: USB 3/4 show up as FC/LFE and 5/6 as RL/RR.
- USB 1/2 = chain A, 3/4 = chain B, 5/6 = FX return, 7/8 = dry input.
- Reading the **selected** patch over SysEx returns its unsaved edit, not the stored one; reading another patch selects it.
- A patch named "Empty" can hold content. `apply` checks the 12 slots, not the name.
- A dump can return a late 8-byte frame; validate size (7705) and index.
- Firmware V1.5.1 uses a different image (7609 bytes); `apply --write` refuses anything but V1.7.0 unless you pass `--force-firmware` (untested, do not).

## Safety

`apply` without `--write` sends nothing. With it: firmware check, backup of the target, content check, read-back.
Wrong ids or values can hang the pedal until a power cycle. Make an official Hotone backup first. Use at your own risk.

## Credits and licences

ToneCraft is free software: Copyright (C) 2026 Daniel Faustino, licensed under the **GNU General Public License v3.0**
(GPL-3.0-only, see `LICENSE`). You may use, study, change and share it; if you distribute a modified version, you must
release its source under the same license. Versions published before 2026-12-04 were MIT.
Third-party code keeps its own license (MIT, compatible with the GPL): `nam2namb.py` keeps its notice in the file.
Fine tuning: the measure, solve, re-measure method was inspired by [retr0h/toneharness](https://github.com/retr0h/toneharness) (MIT); the code is our own.
Interface: motion, materials and typography follow the `apple-design` skill from [gethamster/skills](https://github.com/gethamster/skills) (MIT); the code is our own.
The gear, pedals and room are drawn by ToneCraft in HTML/CSS/SVG; no third-party artwork.

Nothing below is bundled; `setup.sh` fetches it.
Protocol: [jpfaria/hotone-ampero-2](https://github.com/jpfaria/hotone-ampero-2) (MIT), see also
[dtnprt/ampero2-com-re](https://github.com/dtnprt/ampero2-com-re) (MIT). `nam2namb.py` is the Python port of TONE3000's
[nam-binary-loader](https://github.com/tone-3000/nam-binary-loader) converter (MIT, notice kept in the file).
TONE3000 integration uses the official [TONE3000 API](https://www.tone3000.com/api) (free tier: OAuth Select flow and
account lists); downloaded captures belong to their creators and are never bundled. Separation: Demucs (code MIT; the licence of the
`htdemucs_6s` **weights** is disputed, check before commercial use). yt-dlp (Unlicense), ffmpeg, PipeWire, Ardour.
No Hotone firmware, presets, IRs or manuals, and no third-party audio, are included.
