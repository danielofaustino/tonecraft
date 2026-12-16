/* Icones de equipamento desenhados em SVG a partir do equipamento real em que cada modelo da Ampero e baseado.
   Sem fotos nem logotipos: so forma, cor e numero de knobs, para reconhecer de relance. */
(function () {
  const P = [  // [regex em nome + "based on", forma, cor do corpo, cor de destaque]
    [/TS-?808|TS-?9\b|Tube Screamer|Screamood|Green (Drive|9)/i, 'box', '#3d9a56', '#d9efd2'],
    [/Klon|Centaur|Faun/i, 'box', '#c9a24a', '#f4e3b0'],
    [/Big Muff|Muff|Big Pie/i, 'big', '#d7d6d0', '#c0392b'],
    [/Pro ?Co|\bRAT\b|Black Tail/i, 'box', '#1d1d20', '#cfcfcf'],
    [/Blues ?Driver|BD-2|Dr\. Blues/i, 'boss', '#2d63b8', '#e8eef9'],
    [/SD-1|Super Drive|Yellow Drive|OD-1/i, 'boss', '#e9c43b', '#2b2b2b'],
    [/DS-1|Plustortion|Distortion\+/i, 'boss', '#e8792b', '#2b2b2b'],
    [/OCD|Fulltone|Force Drive/i, 'box', '#efefec', '#2b2b2b'],
    [/Bluesbreaker|Blues Butter/i, 'box', '#c9c9c4', '#b08d3c'],
    [/Zendrive|Zen Garden/i, 'box', '#f1f1ee', '#111'],
    [/Fuzz Face|Face Fuzz/i, 'round', '#b8302a', '#ececec'],
    [/Tone ?Bender|Bend Fuzz/i, 'box', '#8b8d8f', '#2b2b2b'],
    [/Rangemaster|Treble Ranger/i, 'box', '#bdbdb8', '#a33'],
    [/Micro Amp|M133/i, 'mxr', '#b9b9b6', '#222'],
    [/AC Booster|Affinity/i, 'mxr', '#f2f2ef', '#2a7'],
    [/BB Preamp|Beefy/i, 'mxr', '#e08a2f', '#222'],
    [/RC Booster|Pristine/i, 'mxr', '#c0c0c8', '#2a5'],
    [/Ross|Comprosso|Dyna ?Comp/i, 'mxr', '#c8402e', '#eee'],
    [/Keeley|Comparoma/i, 'box', '#252528', '#8e6bd6'],
    [/Phase 90|90 Phaser/i, 'mxr', '#ee7a1b', '#222'],
    [/Small Stone|Stone Phaser/i, 'box', '#c7c7c4', '#2b2b2b'],
    [/Uni-?Vibe|Minivibe/i, 'big', '#3a3a3d', '#9a7bd1'],
    [/Whammy|Pitch|Octa|Harmon|Shift/i, 'big', '#c0392b', '#222'],
    [/Cry ?Baby|Cry Wah|Petrus Wah|Sandman/i, 'wah', '#1b1b1d', '#bbb'],
    [/V84[56]|Voxy Wah|Clay Wah|Clyde/i, 'wah', '#2a2a2c', '#c9a24a'],
    [/Wah|Press/i, 'wah', '#2b2d33', '#999'],
    [/Gate|Decimator/i, 'boss', '#26292e', '#3c3'],
    [/Limiter/i, 'boss', '#3a3f47', '#ccc'],
    [/Compress|Sustain|Squeezer/i, 'boss', '#3c7fd1', '#e8eef9'],
    [/Boost|Booster|Enhancer|Creamy/i, 'mxr', '#d8d4c8', '#c33'],
    [/Fuzz/i, 'round', '#6e4aa5', '#ddd'],
    [/Chorus|Ensemble|Liquid|Aozora|SCH-1/i, 'boss', '#6db6e6', '#123'],
    [/Flang/i, 'boss', '#7b51b3', '#eee'],
    [/Trem|Pulser|Helicopter/i, 'boss', '#1f9a8a', '#eee'],
    [/Vibrato/i, 'boss', '#8d2b3b', '#eee'],
    [/Rotary|Leslie|Revolver/i, 'big', '#8b5a2b', '#e9cf9b'],
    [/Phas/i, 'boss', '#f08a24', '#222'],
    [/Tape|Echo|Ekopress|Recaller/i, 'tape', '#d8c79f', '#5a4a2a'],
    [/2290|Vintage Rack/i, 'rack', '#2b2d31', '#e33'],
    [/Analog|BBD|Carbon|Memory/i, 'box', '#3f7d4a', '#cfe3cf'],
    [/Delay|Ping|Ambience|Infidelay|Icy|Glitch|Bloodless|Sweetie|Multitap/i, 'box', '#3a76b5', '#e6eef8'],
    [/Spring/i, 'tank', '#8a6d3b', '#c8c8c8'],
    [/Plate|EMT/i, 'plate', '#bfc3c8', '#555'],
    [/Shimmer|Cloud|Linings|Velvet/i, 'box', '#9fd3e6', '#234'],
    [/Reverb|Studio|Club|Concert|Arena|Hall|Room/i, 'box', '#4b3a7a', '#ddd'],
    [/Filter|VCF|Envelope|Auto|Tilt|Pass|Notch|Peak|Shelf|Talk|Vocal/i, 'boss', '#c6d63a', '#222'],
  ];
  const A = [  // amps e caixas: [regex, tolex, painel, grade, combo?]
    [/Tweed|5F\d|Baseman|TWD/i, '#d7b47a', '#7a5532', '#8e6b3d', 1],
    [/Brown/i, '#6b4426', '#e7dcc2', '#cbb88f', 1],
    [/Silver/i, '#1c1c1e', '#cfd3d8', '#9ea7b3', 1],
    [/Black|blackface|Deluxe|Twin|Vibro|Super Reverb|Prince/i, '#18181a', '#202023', '#bdbdbd', 1],
    [/Marshall|Marshell|JTM|JCM|Plexi|SLP|Super Lead|\bUK\b/i, '#17171a', '#c9a44a', '#d8c9a3', 0],
    [/Vox|Voxy|AC30|AC15/i, '#1d1d1f', '#b8743a', '#7b5b43', 1],
    [/Dual Rect|Rector|Rectifier/i, '#1a1a1c', '#9aa0a6', '#2b2b2b', 0],
    [/Mesa|Messe|Boogie|Mark/i, '#1a1a1c', '#2a2a2d', '#3a3a3a', 0],
    [/Soldano|Soloist/i, '#1a1a1c', '#d9dde2', '#2b2b2b', 0],
    [/Bogner|Boger/i, '#1f3f8a', '#1a1a1c', '#2b2b2b', 0],
    [/Orange|Tang/i, '#ef7d00', '#f3f1ea', '#e9d7b4', 0],
    [/Diezel|Dizzle/i, '#151517', '#2f6fd1', '#2b2b2b', 0],
    [/Friedman|Fryman/i, '#151517', '#e9e9e9', '#2b2b2b', 0],
    [/Engl|Engle/i, '#151517', '#2a2a2d', '#3a3a3a', 0],
    [/EVH|5150|Eddie/i, '#151517', '#c62828', '#2b2b2b', 0],
    [/Dumble|Dumbell/i, '#141416', '#bfc4ca', '#5a5a5a', 1],
    [/Hiwatt|Hiway/i, '#141416', '#f1f1ee', '#2b2b2b', 0],
    [/Matchless|Match/i, '#141416', '#c9c9c9', '#8a2b2b', 1],
    [/Supro|Superb/i, '#26365f', '#c9c9c9', '#7b7f8a', 1],
    [/Bad ?Cat|Kitty/i, '#141416', '#e8dcc0', '#3a3a3a', 1],
    [/Dr\.|Carr/i, '#5a1f24', '#e8dcc0', '#a89a7a', 1],
    [/Jazz|Roland/i, '#161618', '#9a9a9a', '#5a5a5a', 1],
    [/Glacian|Peavey/i, '#161618', '#3fa3c9', '#2b2b2b', 0],
    [/Emperor|Petrus|Pendragon|Superstar|Watchman|Press|Pool|Golden/i, '#18181a', '#9a8a5a', '#3a3a3a', 0],
    [/Ampeg|Ampage|Bass/i, '#2a2b30', '#c9c9c9', '#4a5060', 0],
  ];
  const esc = s => String(s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
  const knobs = (n, y, x0, x1, col) => {
    n = Math.max(1, Math.min(n, 6)); let s = '';
    for (let i = 0; i < n; i++) { const x = n === 1 ? (x0 + x1) / 2 : x0 + (x1 - x0) * i / (n - 1); s += `<circle cx="${x}" cy="${y}" r="3.2" fill="#111" stroke="${col}" stroke-width="1"/><line x1="${x}" y1="${y}" x2="${x}" y2="${y - 2.6}" stroke="#eee" stroke-width=".9"/>`; }
    return s;
  };
  function pedal(shape, body, accent, nk) {
    const sw = (x, y) => `<circle cx="${x}" cy="${y}" r="4.6" fill="#cfd2d6" stroke="#666" stroke-width=".8"/>`;
    const led = (x, y) => `<circle cx="${x}" cy="${y}" r="1.4" fill="#ff4b3e"/>`;
    if (shape === 'wah') return `<path d="M10 52 L14 10 Q20 6 26 10 L30 52 Z" fill="${body}" stroke="#000" stroke-opacity=".4"/><rect x="15" y="14" width="10" height="26" rx="2" fill="${accent}" opacity=".35"/><rect x="9" y="50" width="22" height="4" rx="1" fill="#555"/>`;
    if (shape === 'round') return `<circle cx="20" cy="30" r="17" fill="${body}" stroke="#000" stroke-opacity=".4"/>${knobs(Math.min(nk, 2), 22, 14, 26, accent)}${sw(20, 38)}`;
    if (shape === 'tape') return `<rect x="3" y="12" width="34" height="34" rx="3" fill="${body}" stroke="#000" stroke-opacity=".35"/><circle cx="13" cy="24" r="6" fill="#2b2b2b"/><circle cx="27" cy="24" r="6" fill="#2b2b2b"/><circle cx="13" cy="24" r="1.6" fill="#ddd"/><circle cx="27" cy="24" r="1.6" fill="#ddd"/>${knobs(Math.min(nk, 4), 38, 9, 31, accent)}`;
    if (shape === 'tank') return `<rect x="3" y="16" width="34" height="26" rx="2" fill="${body}" stroke="#000" stroke-opacity=".35"/>${[22, 27, 32, 37].map(y => `<path d="M7 ${y} q2-3 4 0 t4 0 t4 0 t4 0 t4 0 t4 0" fill="none" stroke="${accent}" stroke-width="1.2"/>`).join('')}`;
    if (shape === 'plate') return `<rect x="4" y="10" width="32" height="38" rx="1" fill="${body}" stroke="${accent}"/><rect x="8" y="14" width="24" height="30" fill="none" stroke="${accent}" stroke-dasharray="2 2"/>`;
    if (shape === 'rack') return `<rect x="1" y="20" width="38" height="16" rx="1.5" fill="${body}"/><rect x="4" y="24" width="10" height="5" fill="${accent}" opacity=".8"/>${knobs(Math.min(nk, 4), 28, 19, 35, '#888')}`;
    if (shape === 'mxr') return `<rect x="9" y="8" width="22" height="42" rx="3" fill="${body}" stroke="#000" stroke-opacity=".35"/>${knobs(Math.min(nk, 3), 16, 14, 26, accent)}${led(20, 26)}${sw(20, 41)}`;
    if (shape === 'big') return `<rect x="2" y="8" width="36" height="42" rx="3" fill="${body}" stroke="#000" stroke-opacity=".35"/><rect x="2" y="27" width="36" height="5" fill="${accent}" opacity=".85"/>${knobs(Math.min(nk, 4), 17, 9, 31, accent)}${led(30, 37)}${sw(20, 42)}`;
    if (shape === 'boss') return `<rect x="6" y="6" width="28" height="46" rx="3" fill="${body}" stroke="#000" stroke-opacity=".35"/>${knobs(Math.min(nk, 4), 13, 11, 29, accent)}${led(30, 20)}<rect x="8" y="24" width="24" height="26" rx="2" fill="#000" opacity=".18"/><rect x="10" y="45" width="20" height="3" rx="1" fill="${accent}" opacity=".7"/>`;
    return `<rect x="6" y="6" width="28" height="46" rx="3" fill="${body}" stroke="#000" stroke-opacity=".35"/><rect x="6" y="24" width="28" height="7" fill="${accent}" opacity=".85"/>${knobs(Math.min(nk, 3), 14, 12, 28, '#999')}${led(20, 36)}${sw(20, 44)}`;
  }
  function amp(look, nk, combo, txt) {
    const [, tolex, panel, grille] = look; const tw = /Tweed|5F|Baseman|TWD/i.test(txt);
    const fab = tw ? `<pattern id="tw" width="3" height="3" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="3" height="3" fill="${tolex}"/><rect width="1.4" height="3" fill="#b89558"/></pattern>` : '';
    const fill = tw ? 'url(#tw)' : tolex;
    const diamond = /Vox|Voxy|AC30|AC15/i.test(txt) ? `<path d="M6 26 l4 4 l4-4 l4 4 l4-4 l4 4 l4-4 l4 4 M6 34 l4 4 l4-4 l4 4 l4-4 l4 4 l4-4 l4 4" stroke="#e8d6b0" stroke-width=".9" fill="none" opacity=".7"/>` : '';
    if (combo) return `<defs>${fab}</defs><rect x="2" y="8" width="36" height="44" rx="3" fill="${fill}" stroke="#000" stroke-opacity=".4"/><rect x="4" y="11" width="32" height="9" rx="1" fill="${panel}"/>${knobs(Math.min(nk, 6), 15.5, 8, 32, '#888')}<rect x="5" y="23" width="30" height="26" rx="1.5" fill="${grille}"/>${diamond}`;
    return `<defs>${fab}</defs><rect x="1" y="16" width="38" height="22" rx="3" fill="${fill}" stroke="#000" stroke-opacity=".4"/><rect x="3" y="20" width="34" height="10" rx="1" fill="${panel}"/>${knobs(Math.min(nk, 6), 25, 7, 33, '#555')}<rect x="5" y="32" width="30" height="3" rx="1" fill="${grille}" opacity=".9"/>`;
  }
  function cab(look, n, mic) {
    const [, tolex, , grille] = look; const cols = n >= 4 ? 2 : n, rows = n >= 4 ? 2 : 1, r = n >= 4 ? 6.4 : n === 2 ? 7.6 : 11;
    let s = `<rect x="2" y="8" width="36" height="44" rx="2" fill="${tolex}" stroke="#000" stroke-opacity=".4"/><rect x="4" y="10" width="32" height="40" rx="1.5" fill="${grille}"/>`;
    for (let i = 0; i < rows; i++) for (let j = 0; j < cols; j++) { const cx = 4 + 32 * (j + .5) / cols, cy = 10 + 40 * (i + .5) / rows; s += `<circle cx="${cx}" cy="${cy}" r="${r}" fill="#000" opacity=".22"/>`; }
    if (mic) s += `<rect x="25" y="34" width="5" height="16" rx="2.5" fill="#d0d3d6" stroke="#444" stroke-width=".7" transform="rotate(-20 27 42)"/>`;
    return s;
  }
  function eq() { let s = `<rect x="3" y="12" width="34" height="34" rx="3" fill="#1e1f22"/>`; [0.3, .6, .45, .2, .7, .5, .35].forEach((v, i) => { const x = 7 + i * 4.4; s += `<line x1="${x}" y1="16" x2="${x}" y2="42" stroke="#555"/><rect x="${x - 1.6}" y="${16 + v * 24}" width="3.2" height="3" fill="#ddd"/>`; }); return s; }
  /* Aparencia de um modelo (forma, cores, falantes) para a Sala de timbre desenhar o equipamento em tamanho grande. */
  window.gearLook = function (category, m) {
    const txt = `${m.name} ${m.based_on || ''}`, find = d => A.find(a => a[0].test(txt)) || d;
    const n = /(\d)x(\d+)/.exec(m.name);
    if (category === 'CAB' || category === 'IR') {
      const [, tolex, , grille] = find([0, '#1b1b1d', '', '#34312d']);
      return {kind: 'cab', tolex, grille, speakers: n ? +n[1] : 1, inches: n ? +n[2] : 12, acoustic: /Dreadnought|Jumbo|Orchestral|Auditorium|Bird|acoustic/i.test(txt)};
    }
    if (category === 'NAM' || category === 'CLONE') return {kind: 'amp', tolex: '#23262b', panel: '#2f6f60', grille: '#26282c', combo: !!m.nam?.full_rig, capture: category === 'NAM' ? 'NAM' : 'CLONE'};
    if (category === 'AMP' || category === 'PRE AMP') {
      const [, tolex, panel, grille, combo] = find([0, '#1b1b1d', '#9a9a9a', '#3a3a3a', 0]);
      return {kind: 'amp', tolex, panel, grille, combo: category === 'AMP' && !!combo, rack: category === 'PRE AMP'};
    }
    if (category === 'EQ') return {kind: 'pedal', shape: 'eq', body: '#23262b', accent: '#8fb7d9'};
    if (category === 'VOL') return {kind: 'pedal', shape: 'wah', body: '#2b2d33', accent: '#999'};
    const [, shape, body, accent] = P.find(p => p[0].test(txt)) || [0, 'box', '#4a4f57', '#ccc'];
    return {kind: 'pedal', shape, body, accent};
  };
  window.gearIcon = function (category, m, size = 40) {
    const txt = `${m.name} ${m.based_on || ''}`; const nk = (m.params || []).length || 3; let body = '';
    if (category === 'AMP' || category === 'PRE AMP') {
      const look = A.find(a => a[0].test(txt)) || [0, '#1b1b1d', '#9a9a9a', '#3a3a3a', 0];
      body = amp(look, nk, category === 'PRE AMP' ? 0 : (look[4] || m.classify === 'Clean'), txt);
    } else if (category === 'CAB' || category === 'IR') {
      const look = A.find(a => a[0].test(txt)) || [0, '#1b1b1d', '', '#2f2f2f'];
      const k = /(\d)x(\d+)/.exec(m.name); const user = /^User IR/.test(m.name);
      body = /Dreadnought|Jumbo|Orchestral|Auditorium|Bird|acoustic/i.test(txt) ? `<path d="M20 6 c-7 0-9 9-5 15 c-9 3-9 30 5 30 c14 0 14-27 5-30 c4-6 2-15-5-15z" fill="#c8964f" stroke="#6b4a24"/><circle cx="20" cy="33" r="4" fill="#2b2b2b"/>`
        : cab(look, k ? +k[1] : user ? 1 : 2, category === 'IR');
      if (user) body += `<text x="20" y="7" font-size="7" text-anchor="middle" fill="currentColor" font-family="sans-serif">IR</text>`;
    } else if (category === 'NAM' || category === 'CLONE') {   // modelo carregado: cabeca generica com a sigla
      body = amp([0, '#24262b', '#3c8f7a', '#2f2f2f'], Math.min(nk, 5), 0, txt) + `<text x="20" y="13" font-size="7.5" text-anchor="middle" fill="currentColor" font-family="sans-serif">${category === 'NAM' ? 'NAM' : 'CLO'}</text>`;
    } else if (category === 'EQ') body = eq();
    else if (category === 'VOL') body = `<path d="M8 52 L12 14 Q20 9 28 14 L32 52 Z" fill="#2b2d33"/><rect x="11" y="18" width="18" height="30" rx="2" fill="#000" opacity=".25"/>`;
    else { const p = P.find(p => p[0].test(txt)) || [0, 'box', '#4a4f57', '#ccc']; body = pedal(p[1], p[2], p[3], nk); }
    return `<svg viewBox="0 0 40 56" width="${size}" height="${size * 1.4}" role="img" aria-label="${esc(m.label || m.name)}" xmlns="http://www.w3.org/2000/svg">${body}</svg>`;
  };
})();
