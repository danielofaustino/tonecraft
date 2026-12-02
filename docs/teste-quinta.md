# Roteiro de testes na Ampero: quinta, 03/12/2026, à noite

Branch `ampero-fw170-effects`. Tudo abaixo foi preparado e testado só sem a pedaleira (sinais sintéticos, modo que só mostra).
Ordem pensada para ir do que só lê ao que grava. Pare em qualquer erro e anote.

## 0. Antes de ligar
- [ ] Faça um backup oficial pelo app/editor da Hotone (garantia extra).
- [ ] Ampero ligada pela USB-C, firmware V1.7.0.

## 1. Só leitura
```bash
./guitartone device          # firmware, USB MIDI, NAM/Clone/IR carregados, taxa da USB -> pedal.json
./guitarreel doctor          # lado da gravação (não mudou)
./guitartone backup          # os 300 patches em backups/
```
- [ ] firmware V1.7.0, `nam_firmware_ok: true`
- [ ] anotar a taxa do PipeWire (44.1 ou 48 kHz) em docs/device.md

## 2. Importar os NAM (pelo app do celular, NAM Manage)
- [ ] Os 30 modelos de `nams_irs/tone3000/`, com os nomes sugeridos (tabela no fim). Escolha A2-Lite se o app perguntar.
- [ ] Teste também um arquivo A1 (ex. `nams_irs/CAPTURASNAM2.0/`) para confirmar que é recusado.
- [ ] `./guitartone device` de novo: os nomes aparecem em `nams`?

## 3. Upload de IR (primeira gravação pela USB; só slot vazio)
```bash
./guitartone ir-upload "nams_irs/ampero_44k/V30 412 C SM57 Fat Celestion_44k_2048.wav" N --name "V30 412 Fat"          # mostra
./guitartone ir-upload "nams_irs/ampero_44k/V30 412 C SM57 Fat Celestion_44k_2048.wav" N --name "V30 412 Fat" --write  # envia
```
N = último User IR vazio (ver `device`). O comando salva o inventário em `backups/inventario-*.json`,
recusa slot ocupado e confere depois que só aquele slot mudou.
- [ ] o IR aparece no slot e soa como caixa (teste num patch qualquer, sem salvar)

## 4. Upload de Sound Clone (só slot vazio)
```bash
./guitartone clone-upload "nams_irs/Capturas/CORY WONG.clo" N            # mostra
./guitartone clone-upload "nams_irs/Capturas/CORY WONG.clo" N --write    # envia
```
- [ ] aparece em `clones` e toca

## 5. DSP (ler na tela da unidade ou no editor) -> `pedal.json` `"dsp_cost"`
- [ ] NAM sozinho ___ %  - [ ] NAM + CAB ___ %  - [ ] NAM + IR ___ %  - [ ] NAM + DRV + DLY + RVB ___ %
- [ ] o que acontece quando não cabe? ___

## 6. Timbre com NAM (sem salvar)
```bash
./guitartone cabs                                                     # mede caixas e IRs (inclui o IR novo), ~4 min
./guitartone analyze tracks/X.wav --start S --end E --strategy nam    # plano com NAM carregado
./guitartone audition tones/X/plan.json                               # toca sem salvar; --stop volta
./guitartone search tones/X/plan.json --take takes/T --nam            # NAM x amps Hotone por reamp
./guitartone match tones/X/plan.json --take takes/T                   # caixa/IR + EQ
./guitartone ir tones/X/plan.json                                     # IR sob medida
```
- [ ] plano com NAM "amp+caixa" sai sem bloco CAB; com "só amp", com CAB/IR
- [ ] DSP estimado vs. o que a unidade mostra

## 7. IRs de fábrica (York Audio)
- [ ] identificar no editor/manual quais IRs de fábrica são York Audio e anotar em `pedal.json` `"factory_ir_vendor"`

## 8. Fim
- [ ] voltar ao patch de referência A58-5 "VLUX REF"
- [ ] me mandar o resultado de cada passo

## Nomes dos NAM (até 16 caracteres)
Limpo: Deluxe Rev Cln · Two Rock · Two Rock -6dB · Dumble Jazz Cln · Dumble Normal · Dumble Bright · Dumble Lead
Crunch: Tweed 5E3 Crnch · AC30 Normal · AC30 Mid Shift · Plexi Max · Plexi Hot Mid · Plexi Hot Max · Plexi Hot Hi · Plexi Hot Sat
Drive: JCM800 Clean · JCM800 Edge · JCM800 Crunch · JCM800 Hot · JCM800 Lead · JCM800 HiGain · Recto Green · Recto Orange ·
Recto Red · 5150 Blue · 5150 Blue TS9 · 5150 Red · 5150 Red TS9 · JVM OD1 · 5150III M77
