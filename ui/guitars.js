/* ToneCraft: desenhos genericos de guitarra (sem marca, sem headstock de fabricante) para o guitarrista reconhecer o tipo
   do instrumento dele. Escolher um tipo preenche captadores, chave e split no formulario da guitarra. */
(function () {
  const BODY = {   // silhuetas em viewBox 0 0 120 300 (corpo embaixo, braco para cima)
    s: 'M60 290 C20 290 6 270 8 250 C10 232 22 222 22 212 C22 200 14 190 18 170 C21 156 30 148 36 152 C42 156 44 170 50 178 L70 178 C76 172 80 160 88 160 C96 160 100 172 98 186 C96 200 98 210 100 216 C108 232 114 248 112 262 C110 280 96 290 60 290 Z',
    super: 'M60 288 C22 288 10 270 12 252 C14 234 24 226 24 214 C24 200 12 186 16 164 C18 152 24 144 30 146 C36 152 42 170 50 178 L70 178 C76 168 82 154 90 152 C96 152 100 162 98 180 C96 198 96 208 98 214 C106 230 110 246 108 262 C106 280 94 288 60 288 Z',
    t: 'M60 290 C24 290 10 278 10 258 C10 240 18 230 18 218 C18 206 12 196 14 182 C16 168 30 160 44 162 C50 163 52 170 52 176 L68 176 C70 182 76 190 88 190 C102 190 106 200 104 212 C102 222 110 234 110 252 C110 278 96 290 60 290 Z',
    lp: 'M60 292 C18 292 8 270 10 250 C12 232 22 226 20 212 C18 198 12 188 18 176 C24 164 40 160 52 168 L68 168 C70 180 80 188 92 186 C104 184 108 198 104 212 C100 224 112 236 110 256 C108 280 96 292 60 292 Z',
    sg: 'M60 288 C26 288 14 272 16 254 C18 238 28 232 28 220 C28 208 16 200 18 184 C19 172 24 160 30 156 C34 166 42 176 52 180 L68 180 C78 176 86 166 90 156 C96 160 101 172 102 184 C104 200 92 208 92 220 C92 232 102 238 104 254 C106 272 94 288 60 288 Z',
    semi: 'M60 292 C14 292 4 270 6 248 C8 228 20 222 20 210 C20 198 8 190 10 172 C12 154 30 146 40 156 C46 162 48 172 52 176 L68 176 C72 172 74 162 80 156 C90 146 108 154 110 172 C112 190 100 198 100 210 C100 222 112 228 114 248 C116 270 106 292 60 292 Z',
    offset: 'M58 292 C18 292 6 274 10 254 C14 238 26 228 24 214 C22 200 8 192 12 172 C16 156 32 150 42 158 C48 164 48 172 52 178 L70 178 C78 170 86 164 96 168 C108 174 104 190 100 204 C96 218 108 230 110 250 C112 276 96 292 58 292 Z',
  };
  const FINISH = {   // [cor 1, cor 2 (borda do degrade), cor da escala]
    s: ['#f0c15a', '#5a2410', '#3a2316'], super: ['#24262b', '#0d0e10', '#1e1611'], t: ['#e9c27a', '#b88a3e', '#d9b77a'],
    lp: ['#e2a64b', '#5c1a10', '#2e1c12'], sg: ['#8e1f1a', '#4a0d0a', '#2a1a12'], semi: ['#e39a3c', '#4a1c0c', '#2e1c12'], offset: ['#9fd4c6', '#6aa597', '#3a2316'],
  };
  // altura (y) de cada captador por formato: [ponte, meio, braco]
  const PY = { s: [250, 224, 198], super: [248, 222, 196], t: [256, 0, 200], lp: [238, 0, 200], sg: [240, 0, 204], semi: [240, 0, 202], offset: [248, 0, 200] };

  window.GUITAR_TYPES = [
    { id: 's-sss', shape: 's', label: 'S-style · SSS', hint: tl('3 singles, chave de 5 posições'), pickups: { ponte: 'single', meio: 'single', braco: 'single' }, positions: ['ponte', 'ponte+meio', 'meio', 'meio+braco', 'braco'], split: '' },
    { id: 's-hss', shape: 's', label: 'S-style · HSS', hint: tl('humbucker na ponte, singles no meio e no braço'), pickups: { ponte: 'humbucker', meio: 'single', braco: 'single' }, positions: ['ponte', 'ponte+meio', 'meio', 'meio+braco', 'braco'], split: 'ponte' },
    { id: 'super-hh', shape: 'super', label: 'Superstrat · HH', hint: tl('2 humbuckers, chave de 3'), pickups: { ponte: 'humbucker', meio: 'nenhum', braco: 'humbucker' }, positions: ['ponte', 'ponte+braco', 'braco'], split: '' },
    { id: 'super-hsh', shape: 'super', label: 'Superstrat · HSH', hint: tl('humbuckers nas pontas, single no meio'), pickups: { ponte: 'humbucker', meio: 'single', braco: 'humbucker' }, positions: ['ponte', 'ponte+meio', 'meio', 'meio+braco', 'braco'], split: '' },
    { id: 't-ss', shape: 't', label: 'T-style · SS', hint: tl('single na ponte (inclinado) e no braço'), pickups: { ponte: 'single', meio: 'nenhum', braco: 'single' }, positions: ['ponte', 'ponte+braco', 'braco'], split: '' },
    { id: 'lp-hh', shape: 'lp', label: 'Single-cut · HH', hint: tl('corpo maciço de um corte, 2 humbuckers'), pickups: { ponte: 'humbucker', meio: 'nenhum', braco: 'humbucker' }, positions: ['ponte', 'ponte+braco', 'braco'], split: '' },
    { id: 'lp-p90', shape: 'lp', label: 'Single-cut · P90', hint: tl('corpo de um corte com 2 P90 (soapbar)'), pickups: { ponte: 'p90', meio: 'nenhum', braco: 'p90' }, positions: ['ponte', 'ponte+braco', 'braco'], split: '' },
    { id: 'sg-hh', shape: 'sg', label: tl('Double-cut fino · HH'), hint: tl('corpo fino de dois chifres pontudos'), pickups: { ponte: 'humbucker', meio: 'nenhum', braco: 'humbucker' }, positions: ['ponte', 'ponte+braco', 'braco'], split: '' },
    { id: 'semi-hh', shape: 'semi', label: tl('Semi-acústica · HH'), hint: tl('corpo grande com furos em f'), pickups: { ponte: 'humbucker', meio: 'nenhum', braco: 'humbucker' }, positions: ['ponte', 'ponte+braco', 'braco'], split: '' },
    { id: 'offset-ss', shape: 'offset', label: 'Offset · SS', hint: tl('cintura deslocada, 2 singles'), pickups: { ponte: 'single', meio: 'nenhum', braco: 'single' }, positions: ['ponte', 'ponte+braco', 'braco'], split: '' },
  ];

  function pickup(type, y, slant) {
    const x = 47, w = 26, rot = slant ? ` transform="rotate(-8 60 ${y})"` : '';
    if (type === 'humbucker') return `<g${rot}><rect x="${x}" y="${y - 7}" width="${w}" height="14" rx="2" fill="#141414" stroke="#c9c9c9" stroke-width=".6"/>`
      + [0, 1, 2, 3, 4, 5].map(i => `<circle cx="${x + 3.5 + i * 3.8}" cy="${y - 3}" r=".9" fill="#bdbdbd"/><circle cx="${x + 3.5 + i * 3.8}" cy="${y + 3}" r=".9" fill="#bdbdbd"/>`).join('') + '</g>';
    if (type === 'p90') return `<g${rot}><rect x="${x - 1}" y="${y - 5.5}" width="${w + 2}" height="11" rx="2.5" fill="#efe3c2" stroke="#7a6a48" stroke-width=".6"/>`
      + [0, 1, 2, 3, 4, 5].map(i => `<circle cx="${x + 3.5 + i * 3.8}" cy="${y}" r=".9" fill="#8b7b58"/>`).join('') + '</g>';
    if (type === 'single') return `<g${rot}><rect x="${x}" y="${y - 3.5}" width="${w}" height="7" rx="3.5" fill="#f2eee4" stroke="#8d877a" stroke-width=".6"/>`
      + [0, 1, 2, 3, 4, 5].map(i => `<circle cx="${x + 3.5 + i * 3.8}" cy="${y}" r=".8" fill="#77716a"/>`).join('') + '</g>';
    return '';
  }

  window.guitarSVG = function (t, size = 120, uid = Math.random().toString(36).slice(2, 7)) {
    const [c1, c2, fb] = FINISH[t.shape], py = PY[t.shape], g = 'g' + uid;
    // so o corpo e o comeco do braco: o formato do corpo e o que diferencia os tipos
    let s = `<svg viewBox="2 118 116 178" width="${Math.round(size * 116 / 178)}" height="${size}" role="img" aria-label="${t.label}" xmlns="http://www.w3.org/2000/svg">`
      + `<defs><radialGradient id="${g}" cx=".5" cy=".7" r=".62"><stop offset=".35" stop-color="${c1}"/><stop offset="1" stop-color="${c2}"/></radialGradient></defs>`;
    // headstock generico (pa simples) e tarraxas
    s += `<path d="M51 40 L50 12 Q60 4 70 12 L69 40 Z" fill="#2a1d14" stroke="#120c08" stroke-width=".8"/>`
      + [16, 24, 32].map(y => `<circle cx="47" cy="${y}" r="2.2" fill="#cfcfcf"/><circle cx="73" cy="${y}" r="2.2" fill="#cfcfcf"/>`).join('');
    s += `<rect x="53" y="38" width="14" height="150" fill="${fb}" stroke="#120c08" stroke-width=".6"/>`
      + Array.from({ length: 16 }, (_, i) => `<line x1="53" x2="67" y1="${46 + i * 8.6}" y2="${46 + i * 8.6}" stroke="#c9c2b4" stroke-width=".5"/>`).join('');
    s += `<path d="${BODY[t.shape]}" fill="url(#${g})" stroke="#0c0806" stroke-width="1.2"/>`;
    if (t.shape === 'lp') s += `<path d="${BODY.lp}" fill="none" stroke="#efe3c2" stroke-width="1" transform="translate(60 230) scale(.96) translate(-60 -230)"/>`;
    if (t.shape === 's' || t.shape === 'super') s += `<path d="M40 186 C30 196 30 214 36 228 C40 240 52 262 62 266 L84 262 C90 250 86 236 82 226 C78 214 84 204 80 190 Z" fill="${t.shape === 'super' ? '#111' : '#f4f1ea'}" opacity="${t.shape === 'super' ? .5 : .92}"/>`;
    if (t.shape === 't') s += `<path d="M46 186 C34 196 32 214 38 236 L58 244 L72 236 L72 186 Z" fill="#1a1a1a" opacity=".85"/><rect x="40" y="246" width="40" height="20" rx="2" fill="#bfbfbf" stroke="#6d6d6d" stroke-width=".6"/>`;
    if (t.shape === 'semi') s += `<path d="M24 212 c-6 10 4 20 -2 32 M96 212 c6 10 -4 20 2 32" stroke="#1a0c05" stroke-width="2.4" fill="none" stroke-linecap="round"/>`;
    if (t.shape !== 't') s += `<rect x="50" y="${py[0] + 16}" width="20" height="5" rx="1" fill="#bfbfbf"/>`;
    const pk = t.pickups;
    s += pickup(pk.braco, py[2], false) + (py[1] ? pickup(pk.meio, py[1], false) : '') + pickup(pk.ponte, py[0], t.shape === 't' || (t.shape === 's' && pk.ponte === 'single'));
    [[88, 254], [94, 270], [80, 276]].forEach(([x, y]) => s += `<circle cx="${x}" cy="${y}" r="3.4" fill="#1c1c1c" stroke="#d8c690" stroke-width=".6"/>`);
    return s + '</svg>';
  };
})();
