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

## Segunda rodada: NAM escolhido pelo perfil medido (mesma noite)

Os 30 NAM foram medidos por reamp (`guitartone nams`, 469 s, só leitura) com um DI sintético, em Input −6/0/+6 dB.
Com esses perfis, a análise do mesmo trecho escolheu **NAM 10 (5150III + M77, só amp), Input −6, CAB Super 4x10 A + EQ**.
A confiança é 0.18: o 2º colocado, Recto Red, ficou perto.

Prova por reamp: o **sinal seco de Daniel** (USB 7 do take 230350, 12 s) foi tocado pela pedaleira através de cada plano,
num buffer de patch vazio, sem salvar. Delay e reverb ficaram fora: a comparação é só de timbre.

| Plano | Distância espectral (dB) | Distância fechada |
|---|---|---|
| Seco (sem nada) | 11.99 | 0% |
| Plano antigo (NAM 18 Plexi + UK Green 4x12 + EQ) | 8.64 | 33% |
| Plano novo com gate automático (Smooth Gate no padrão) | 13.16 | pior que seco |
| **Plano novo sem gate** (NAM 10 + Super 4x10 A + EQ do perfil) | **6.73** | **52%** |
| Referência vs ela mesma | 1.84 | 100% |

**Conclusões:**
- **A escolha pelo perfil medido melhorou:** 8.64 → 6.73 dB, ou 33% → 52% do caminho, no mesmo DI e no mesmo caminho de reamp.
- **O gate no valor de fábrica estragou o resultado:** ele cortou as notas (variação de nível 11 dB, contra 2.4 na
  referência). Por isso o programa agora **não adiciona o gate sem calibração**: só avisa. Falta o `gate-cal`, que deve
  achar por reamp o maior limiar que não piora a distância.
- **Os números do reamp não batem com os da gravação ao vivo.** O plano antigo dá 8.64 dB por reamp e 4.83 dB no take
  gravado tocando. Provável causa: o nível do DI que entra na chain no reamp. `USB_GAIN` foi calibrado com outro
  REC LEVEL 7/8, e o NAM é sensível ao nível de entrada. Compare sempre planos pelo **mesmo** caminho.

## Wonderful Tonight (Eric Clapton, ao vivo), 04/12/2026

Timbre montado por Daniel no app (gostou muito do som): NAM Slot 22 (Plexi PX45, Input −6) → CAB Voxy Custom 1x10 →
Graphic EQ (500 Hz +6, 250 Hz +1,6, 125 Hz −2,3…) → Small Plate → AI Gate. Referência: 16 s de guitarra separada; a
análise classificou a guitarra como **limpa** (score 0,14), sem delay e sem cauda de reverb detectada.

| Take | Duração | Distância espectral timbre / seco (dB) | Distância fechada | MFCC timbre / seco |
|---|---|---|---|---|
| 065358 | 52 s | 7.74 / 6.47 | −32% | 94.0% / 88.4% |
| 065520 | 96 s | 8.48 / 7.72 | −15% | 92.4% / 86.5% |
| **065702 (o vídeo)** | 55 s | **7.26 / 5.87** | **−42%** | **93.8% / 89.1%** |
| Referência vs ela mesma | | 2.53 | 100% | 98.5% |

**Leitura honesta:**
- A **textura** do timbre aproximou: a similaridade MFCC sobe de ~89% (seco) para ~94%, perto do teto de 98,5%.
- O **equilíbrio de frequências** se afastou: o seco já estava mais perto da gravação (5,9 dB) do que o timbre (7,3 dB).
  O suspeito principal é o EQ com +6 dB em 500 Hz e a caixa 1x10.
- A gravação original é **limpa**, e o NAM usado é um Plexi saturado com Input −6. Um NAM limpo da lista (Deluxe Reverb ou
  Dumble Jazz Clean) com o Input calibrado deve chegar mais perto. Confira pelo ouvido, que é o que vale.
- Próximo passo: rodar "Só caixa e EQ" com o take 065702 para corrigir o equilíbrio sem mudar o NAM de que você gostou.

Mesmo método da primeira rodada (distância espectral 100 Hz–6 kHz, MFCC sem o nível), só leitura dos arquivos.
