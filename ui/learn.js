/* ToneCraft · Aprender: timbragem na Ampero II Stage, ao vivo e em gravação.
   "Medido" = medido na unidade do Daniel (firmware 1.7.0, dez/2026). O resto é prática geral de timbragem: ponto de partida, não regra. */
window.LESSONS = [
  {
    id: 'ordem', title: 'A ordem dos efeitos', tags: ['ao vivo', 'gravação'], body: [
      ['p', 'A ordem muda o som tanto quanto o ajuste. A corrente clássica, que o ToneCraft monta sozinho:'],
      ['chain', ['Gate / Compressor', 'Wah', 'Drive', 'Amp ou NAM', 'Caixa ou IR', 'EQ', 'Modulação', 'Delay', 'Reverb']],
      ['ul', [
        'Gate no começo: corta o chiado da guitarra antes de o drive e o amp amplificarem.',
        'Compressor antes do drive: segura a dinâmica em timbres limpos e funk. Em high gain quase nunca precisa: o ganho já comprime.',
        'Drive antes do amp: empurra o amp, como um pedal de verdade na frente de um amplificador.',
        'Caixa ou IR logo depois do amp: é o "alto-falante + microfone". Sem ela, na linha, o som fica áspero.',
        'Delay e reverb no fim: assim as repetições saem limpas, e não distorcidas pelo amp.',
      ]],
      ['tip', 'A Ampero II Stage tem 12 blocos por patch (2 correntes de 6) e 5 cenas.'],
    ]
  },
  {
    id: 'ganho', title: 'Ganho, chiado e noise gate', tags: ['ao vivo', 'gravação'], body: [
      ['p', 'Chiado em high gain é normal: o amp amplifica o ruído da guitarra e dos cabos junto com as notas. A solução não é tirar ganho; é organizar onde ele entra.'],
      ['ul', [
        'Ganho é dividido: um pouco no drive, um pouco no amp. Ganho total demais só aumenta chiado e compressão.',
        'No NAM, o knob Input faz o papel do ganho: −6 dB costuma limpar bastante sem perder caráter.',
        'O gate deve abrir alguns dB acima do chiado da SUA guitarra e bem abaixo do nível em que você toca, para não cortar o sustain nem o fim das notas.',
        'Teste o gate tocando uma nota longa e deixando morrer: se ela "some de repente", o limiar está alto demais.',
      ]],
      ['measured', 'Medido: com o gate no valor de fábrica, o timbre ficou menos parecido com a gravação original (as notas foram cortadas). Por isso o ToneCraft só põe gate depois de calibrar.'],
    ]
  },
  {
    id: 'nam', title: 'NAM, amp da Hotone e Sound Clone', tags: ['ao vivo', 'gravação'], body: [
      ['p', 'Os três reproduzem um amplificador, com custo e flexibilidade diferentes.'],
      ['ul', [
        'Amp da Hotone: leve no DSP, todos os knobs funcionam como no amp real. Ótimo para mexer ao vivo.',
        'NAM (A2, firmware 1.7.0): uma "foto" muito fiel de um amp real num ajuste específico. Os knobs ficam limitados a Input, Output e EQ.',
        'Sound Clone (.clo): capturas no formato da Hotone, mais leves que o NAM.',
        'Captura "full rig" (amp + caixa): não coloque caixa/IR depois, senão ficam duas caixas e o som abafa.',
        'Captura "só amp": precisa de caixa ou IR depois.',
      ]],
      ['measured', 'Medido: um NAM ocupa 78% do DSP. NAM + caixa continua 78%; NAM + drive + delay + reverb vai a 91%.'],
    ]
  },
  {
    id: 'ir', title: 'Caixa e IR', tags: ['ao vivo', 'gravação'], body: [
      ['p', 'IR é a "impressão" de uma caixa + microfone. Ela define boa parte do grave, do médio e do brilho que se ouve.'],
      ['ul', [
        'Indo em linha (mesa, PA, interface, fone), sempre use caixa ou IR.',
        'Ligando num amplificador de verdade (entrada ou retorno), tire a caixa: o alto-falante real já faz esse papel.',
        'Variações "Dark", "Fat" e "Balanced" de um mesmo IR mudam o microfone: comece pelo Balanced e ajuste.',
        'V30 soa médio e agressivo (rock e metal); Greenback é mais vintage; Creamback fica entre os dois.',
      ]],
      ['measured', 'Medido: a Ampero usa IRs de 2048 amostras a 44,1 kHz. O ToneCraft converte qualquer WAV para esse formato; cortar um IR de 500 ms mantém mais de 99,9% da energia. Os seus IRs York Audio estão nos User IR 1 a 5.'],
    ]
  },
  {
    id: 'eq', title: 'EQ para palco × gravação', tags: ['ao vivo', 'gravação'], body: [
      ['p', 'O mesmo timbre soa diferente no fone, numa caixa de PA e numa mixagem. Ajuste para o destino.'],
      ['ul', [
        'Ao vivo, corte graves abaixo de ~80–100 Hz: o PA e o baixo agradecem, e a guitarra fica mais definida.',
        'Para atravessar a banda, a região de 1,5–3 kHz pesa mais que o grave.',
        'Na gravação, deixe espaço para o baixo e a voz: a guitarra sozinha pode parecer fina, mas na mix encaixa.',
        'Volume engana: som mais baixo parece mais fino e sem grave. Compare sempre no mesmo volume.',
      ]],
      ['measured', 'Medido: a gravação parecia "pior" que o fone só porque o volume do notebook estava em 30%. Na mesma altura, era o mesmo som.'],
    ]
  },
  {
    id: 'cenas', title: 'Cenas e footswitches ao vivo', tags: ['ao vivo'], body: [
      ['p', 'Cada patch tem 5 cenas. Uma cena liga e desliga blocos e muda knobs sem trocar de patch, ou seja, sem o "buraco" no som da troca.'],
      ['ul', [
        'Use um patch por música e cenas para base, solo e limpo.',
        'Na cena de solo, suba um pouco o volume (Output) e o delay, em vez de mais ganho.',
        'Ative o "trail" no delay e no reverb para as repetições não cortarem ao trocar de cena.',
      ]],
      ['tip', 'No ToneCraft, editar o patch pela USB só funciona na cena 1; ele volta para ela sozinho.'],
    ]
  },
  {
    id: 'dsp', title: 'Orçamento de DSP', tags: ['ao vivo', 'gravação'], body: [
      ['p', 'Cada bloco consome parte do processador. A porcentagem aparece no canto superior direito da tela da Ampero.'],
      ['measured', 'Medido: NAM 78%, caixa ~0%, drive + delay + reverb juntos 13%.'],
      ['ul', [
        'Com NAM sobram ~20%: dá para um drive, um EQ, um delay e um reverb.',
        'Se faltar espaço, o ToneCraft tira primeiro a modulação, depois o compressor, o reverb e o EQ. O gate é o último a sair.',
      ]],
    ]
  },
  {
    id: 'saidas', title: 'Níveis, saídas e USB', tags: ['ao vivo', 'gravação'], body: [
      ['ul', [
        'Para o PA, use a saída balanceada (XLR) em nível de linha. Para um amp de guitarra, use nível de instrumento.',
        'Em mono, use a saída L/MONO: os efeitos estéreo são somados.',
        'O EQ global da Ampero não afeta a USB: o que vai para o computador sai antes dele.',
        'REC LEVEL (Global › USB Audio) define o nível gravado. Mire em picos de −12 a −6 dB no medidor.',
        'Deixe o volume da saída "Ampero" no computador em 100% e controle o volume pelo knob da pedaleira.',
      ]],
      ['measured', 'Medido: o REC LEVEL 1/2 estava em −12 dB e a guitarra gravada não passava de −28 dB. 0 dB ainda deixa folga.'],
    ]
  },
  {
    id: 'gravar', title: 'Gravar pensando no depois', tags: ['gravação'], body: [
      ['p', 'O ToneCraft grava ao mesmo tempo o som com efeitos (USB 1/2) e o sinal seco da guitarra (USB 7/8).'],
      ['ul', [
        'Com o sinal seco dá para refazer o timbre depois (reamp) sem tocar de novo.',
        'É com o seu sinal seco que o "Aproximar da gravação" compara e ajusta caixa, EQ e NAM.',
        'Grave alguns segundos de silêncio no começo: o ToneCraft usa isso para medir o chiado e calibrar o gate.',
      ]],
    ]
  },
  {
    id: 'ambiente', title: 'Delay e reverb no palco', tags: ['ao vivo'], body: [
      ['ul', [
        'A sala já soma reverb: ao vivo, use menos mix que na gravação.',
        'Delay no tempo da música (tap tempo) soa mais limpo que um tempo solto.',
        'Delay com mix baixo e poucas repetições engorda o solo sem embolar.',
      ]],
    ]
  },
];
