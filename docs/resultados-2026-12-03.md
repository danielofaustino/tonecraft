# Resultado de similaridade: 03/12/2026

Primeiro timbre criado pelo app com a estratégia NAM e tocado por Daniel na Ampero II Stage (firmware 1.7.0).
Daniel, ouvindo: "o clone sozinho, sem nenhuma edição minha, está muito muito bom".

## O que foi comparado

- **Referência:** guitarra separada (Demucs htdemucs_6s) de *Cry For You* (cover de Andy Timmons por Jack Thammarat),
  trecho de 10 s escolhido no app (`tones/Cry_For_You_.../guitarra.wav`).
- **Timbre (plano no momento da gravação):** NAM Slot 18 (Plexi PX45, só amp) → CAB UK Green 4x12 → Graphic EQ →
  Digital Delay S → Small Plate. Montado sem salvar (audition).
- **Gravações de Daniel (mesma noite):** `takes/20261203-230253` e `takes/20261203-230350`.
  - Timbre: USB 1/2, saída da chain A.
  - Linha de base: USB 7, sinal seco da mesma guitarra no mesmo take.

## Resultados

| Take | Métrica | Timbre (USB 1/2) | Seco (USB 7) | Referência vs ela mesma |
|---|---|---|---|---|
| 230253 | Distância espectral (dB, 100 Hz–6 kHz, menor = melhor) | **4.83** | 9.38 | 1.84 |
| 230253 | Similaridade MFCC (cosseno, %) | **87.3%** | 62.3% | 98.7% |
| 230253 | **Distância fechada** (ver método) | **60%** | 0% | 100% |
| 230350 | Distância espectral (dB) | **5.24** | 10.68 | 1.84 |
| 230350 | Similaridade MFCC (%) | **88.0%** | 61.1% | 98.7% |
| 230350 | **Distância fechada** | **62%** | 0% | 100% |

Caráter da distorção (crista, variação de nível em dB):
- referência: 9.5 e 2.4;
- timbre: 7.1 e 14.6 (230253) e 7.1 e 7.4 (230350);
- seco: 7.6 e 11.3 (230253) e 7.3 e 12.4 (230350).

A variação de nível das gravações é bem maior que a da referência. Isso mede mais o jeito de tocar (pausas, dinâmica)
do que o timbre: ver ressalvas.

**Resumo:** o timbre gerado leva a guitarra de Daniel **~61% do caminho** entre o som seco e a gravação original no
equilíbrio de frequências. A similaridade MFCC sobe de **~62% (seco) para ~88% (timbre)**; o teto prático é 98.7%,
que é a referência comparada com ela mesma.

## Método

- **Distância espectral:** a mesma métrica do `reamp.py`. Espectro médio (LTAS) em 1/6 de oitava, suavizado; desvio
  RMS da diferença entre 100 Hz e 6 kHz, sem o nível médio. Notas diferentes pesam pouco porque é uma média longa.
- **Distância fechada:** `(d_seco − d_timbre) / (d_seco − d_ref×ref)`.
  - 0% = igual ao sinal seco; 100% = tão perto quanto a própria referência de si mesma (metade × metade).
  - É a métrica principal porque desconta o quanto a própria gravação varia.
- **Similaridade MFCC:** cosseno entre as médias de 12 coeficientes MFCC (sem o c0, que é o nível), 40 bandas mel
  de 60 Hz a 8 kHz, só quadros com som.
- Feito offline (só leitura) sobre os arquivos gravados; nada foi enviado à pedaleira.

## Ressalvas (confiança média)

- **Frases diferentes:** Daniel não tocou as mesmas notas da referência. As métricas são médias longas para reduzir
  isso, mas notas, palhetada e captador ainda contam.
- **Referência curta:** 10 s, separada por Demucs (artefatos e vazamento da mix), já mixada, masterizada e comprimida
  em codec.
- **O plano foi ajustado:** na hora da gravação o NAM era o Slot 18 (Plexi), não o Slot 11 (Deluxe) que a análise
  sugeriu primeiro. O arquivo do plano está marcado como editado no app.
- **Sem a linha de base "estratégia antiga" (amp Hotone):** pediria reamp do sinal seco pela pedaleira. Fica para a
  próxima sessão; o comando é `guitartone search --take`.
- **REC LEVEL 1/2 em −12 dB:** a gravação ficou com pico em −28 dB. As métricas ignoram o nível, mas o ruído pesa
  um pouco mais.
