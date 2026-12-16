/* Sala de timbre: a corrente da Ampero como equipamento na sua frente. Todo timbre passa por aqui: patch da pedaleira, clonado de video ou do zero.
   Usa $, el, post, say, go, S, lib, CAT, ed do index.html e os dialogos de flow.js. */
const HEAD = ['AMP', 'PRE AMP', 'NAM', 'CLONE'], BOX = ['CAB', 'IR'];
const CATN = {DYN: tl('Dinâmica'), FREQ: tl('Filtro e pitch'), WAH: 'Wah', DRV: 'Drive', AMP: 'Amp', 'PRE AMP': tl('Pré-amp'), NAM: 'NAM', CLONE: 'Sound Clone', CAB: tl('Caixa'), IR: 'IR', EQ: 'EQ', MOD: tl('Modulação'), DLY: 'Delay', RVB: 'Reverb', VOL: 'Volume'};
const NOTE = {'1/2': 2, '1/4.': 1.5, '1/4': 1, '1/4T': 2 / 3, '1/8.': .75, '1/8': .5, '1/8T': 1 / 3, '1/16.': .375, '1/16': .25};   // em batidas (igual a beats.py)
const noteName = n => n.replace('.', tl(' pontuada')).replace('T', tl(' tercina'));
const clamp = (v, a, b) => Math.max(a, Math.min(b, v)), br = (v, d = 1) => (+v).toLocaleString(LOCALE, {maximumFractionDigits: d}), clone = x => JSON.parse(JSON.stringify(x));
const modelOf = b => model(b.category, b.model) || {name: b.model, label: b.model, params: []};
const title = b => modelOf(b).label.replace(/^(NAM Slot|User IR|Sound Clone) \d+: /, '');

/* ---------- parametros ---------- */
const isSwitch = p => (p.step || 1) >= 1 && p.max - p.min <= 3 && Number.isInteger(p.max - p.min);
const isBand = p => /^[\d.]+k?Hz$/.test(p.name);
const isLog = p => p.min > 0 && p.max / p.min >= 50;
const val = (b, p) => b.knobs.find(k => k.index === p.i)?.value ?? p.def;
const toF = (p, v) => clamp(isLog(p) ? Math.log(v / p.min) / Math.log(p.max / p.min) : (v - p.min) / (p.max - p.min || 1), 0, 1);
const fromF = (p, f) => snap(p, isLog(p) ? p.min * (p.max / p.min) ** f : p.min + f * (p.max - p.min));
function snap(p, v) { const s = p.step || 1; return clamp(+(Math.round((v - p.min) / s) * s + p.min).toFixed(3), p.min, p.max) }
function unit(b, p) {
  if (/^Time( [LR\d])?$/.test(p.name) || p.name === 'Pre Delay') return ' ms';
  if (/Cut$|^Freq$|Pass$/.test(p.name) && p.max >= 500) return ' Hz';
  if (b.category === 'NAM' && p.i < 2 || isBand(p) && p.max === 12 || p.name === 'Threshold' && p.max <= 0) return ' dB';
  return '';
}
/* com Sync ligado, Time e Rate guardam a figura do andamento da pedaleira, nao ms nem Hz */
const syncOf = (b, p) => { const m = /^(Time|Rate)(?: ([LR\d]))?$/.exec(p.name); return m && modelOf(b).params.find(q => [m[2] ? `${m[2]} Sync` : 'Sync', `${p.name} Sync`].includes(q.name)) };
const synced = (b, p) => { const s = syncOf(b, p); return !!s && !!val(b, s) };
function fmt(b, p, v) {
  if (synced(b, p)) return 'Sync';
  if (isSwitch(p)) return p.max - p.min === 1 && p.min === 0 ? (v ? tl('lig.') : tl('desl.')) : br(v, 0);
  if (unit(b, p) === ' Hz' && v >= 1000) return br(v / 1000, 1) + ' kHz';
  return br(v, 2) + unit(b, p);
}

/* ---------- estado, historico, A/B ---------- */
let TONE = localStorage['tc.tone'] || '', back = 'inicio', view = null, bpm = null, ab = {cur: 'A'}, hist = {}, saveT = 0, recT = 0, lastView = 0;
const acc = {A: null, B: null}; let accFrom = 0;
const payload = () => ({tone: edTone, blocks: ed, ...(bpm ? {bpm} : {})});
const store = () => { try { localStorage['tc.ab.' + edTone] = JSON.stringify(ab) } catch {} };

const toneBy = n => lib.tones.find(t => t.name === n), planOf = () => toneBy(edTone)?.plan;
function setTone(n) { if (ed && edTone && n !== edTone) record(); TONE = n; try { localStorage['tc.tone'] = n } catch {} }
async function edload() {
  const t = toneBy(TONE);
  if (!t) { ed = null; edTone = null; return draw() }
  if (edTone === t.name && ed) return draw();
  if (ed && edTone) { record(); flush() }
  try { await cat() } catch (e) { return say(e.message, 1) }
  edTone = t.name; ed = clone(t.plan.blocks); seat(ed); bpm = t.plan.bpm || t.plan.analysis?.bpm || null; view = null; tuned = null;
  let old = null; try { old = JSON.parse(localStorage['tc.ab.' + edTone] || 'null') } catch {}
  ab = old?.cur === 'A' || old?.cur === 'B' ? old : {cur: 'A'};
  ab[ab.cur] = clone(ed); hist = {}; acc.A = acc.B = null; fin = null; record(); const fresh = localStorage['tc.fin'] === edTone; if (fresh) { delete localStorage['tc.fin']; finPanel(true) } else if ($('rsong').hidden === false) songPanel(true); else if (!$('rfin').hidden) finPanel(true); draw(); if (listening()) { whole = true; pump() }
}
/* cada bloco tem um lugar (0-11) na pedaleira: tirar ou por um nao empurra os outros a toa, e os buracos de um patch existente ficam */
function seat(x) {
  let p = -1; for (const b of x) p = b.slot = Math.max(p + 1, b.slot ?? 0);
  let n = 12; for (const b of [...x].reverse()) n = b.slot = Math.min(b.slot, n - 1);
}
/* um resultado calculado (clonagem de novo, aproximar) entra na outra versao: o que voce ja tinha ajustado continua na atual */
const alt = x => x === 'A' ? 'B' : 'A';
function other(blocks, why) { const x = alt(ab.cur); delete ab.fin; into(x, blocks); say(tl`${why} na versão ${x}. Compare com a ${alt(x)}.`) }
/* poe uma corrente inteira na versao x e passa para ela; o que estava la volta com Ctrl+Z */
function into(x, blocks) {
  const h = hist[x] ??= {list: [], at: -1}; if (ab[x] && !h.list.length) { h.list.push(JSON.stringify(ab[x])); h.at = 0 }
  if (ab.cur === x) { record(); view = null; ed = clone(blocks); commit() } else { record(); ab[x] = clone(blocks); pickAB(x) }
}

/* fila unica para a pedaleira: knobs viram "o ultimo valor"; mudanca de corrente manda so as diferencas */
const pend = new Map(); let sending = false, whole = false;
async function pump() {
  if (sending) return; sending = true;
  try {
    while (listening() && (whole || pend.size)) {
      if (whole) { whole = false; pend.clear(); await post('tone/live', payload()); accFrom = performance.now() + 900 }
      else { const [k, v] = pend.entries().next().value; pend.delete(k); await post('tone/param', v) }
    }
  } catch (e) { pend.clear(); whole = false; say(e.message, 1) } finally { sending = false }
}
let unsaved = null;
const flush = async () => { clearTimeout(saveT); const p = unsaved; unsaved = null; if (p) try { await post('tone/save', p) } catch (e) { say(e.message, 1) } };
function saveSoon() { clearTimeout(saveT); unsaved = clone(payload()); remember(); saveT = setTimeout(flush, 500) }
/* a lista na memoria acompanha a edicao: trocar de timbre e voltar nao pode trazer a versao velha */
function remember() { const t = lib.tones.find(t => t.name === edTone); if (t) { t.plan.blocks = clone(ed); if (bpm) t.plan.bpm = bpm } }
function record() {
  clearTimeout(recT); const h = hist[ab.cur] ??= {list: [], at: -1}, s = JSON.stringify(ed);
  if (h.list[h.at] === s) return;
  h.list.splice(h.at + 1); h.list.push(s); if (h.list.length > 80) h.list.shift(); h.at = h.list.length - 1;
  ab[ab.cur] = clone(ed); store(); bar(); if (!$('rfin').hidden) finSoon();
}
/* mudou a corrente (bloco, ordem, liga/desliga, A/B): redesenha, guarda e manda */
function commit() { seat(ed); acc[ab.cur] = null; record(); draw(); if (listening()) { clearTimeout(saveT); unsaved = null; remember(); whole = true; pump() } else saveSoon() }
function setKnob(i, p, v) {
  const b = ed[i]; v = snap(p, v); let k = b.knobs.find(k => k.index === p.i);
  if ((k ? k.value : p.def) === v) return;
  if (!k) b.knobs.push(k = {index: p.i, name: p.name, value: v}); k.value = v;
  if (synced(b, p)) { const s = syncOf(b, p); say(tl('O Sync deste bloco foi desligado: agora vale o valor do knob.')); setKnob(i, s, 0) }
  if (b.sync?.[p.i] && Math.abs(v - noteMs(b.sync[p.i])) > 1) delete b.sync[p.i];
  acc[ab.cur] = null; paint(i, p); saveSoon();
  if (listening()) { pend.set(b.slot + '.' + p.i, {slot: b.slot, index: p.i, value: v}); pump() }
  clearTimeout(recT); recT = setTimeout(record, 400);
}
function undo(d) {
  record(); const h = hist[ab.cur], s = h?.list[h.at + d]; if (!s) return;
  h.at += d; ed = JSON.parse(s); if (view != null && view >= ed.length) view = null;
  ab[ab.cur] = clone(ed); store(); commit();
}
function pickAB(x) {
  if (!ed || ab.cur === x) return;
  record(); const first = !ab[x]; if (first) ab[x] = clone(ed);
  ab.cur = x; ed = clone(ab[x]); if (view != null && view >= ed.length) view = null;
  const keep = acc[x]; commit(); acc[x] = keep; accFrom = performance.now() + 900;
  if (first) say(tl`${x} começou igual a ${x === 'A' ? 'B' : 'A'}. Mude o que quiser e alterne para comparar.`);
}
/* volume de cada versao = som com efeito menos som seco, enquanto voce toca (nao depende da forca da mao) */
const gainOf = x => acc[x]?.n >= 25 ? 10 * Math.log10(acc[x].w / acc[x].d) : null;
function hear(l) {
  if (!listening() || S.job || sending || performance.now() < accFrom || !(l.dry_rms > -50) || l.wet_rms == null) return;
  const a = acc[ab.cur] ??= {w: 0, d: 0, n: 0}; a.w += 10 ** (l.wet_rms / 10); a.d += 10 ** (l.dry_rms / 10); a.n++;
}
function level() {
  const a = gainOf('A'), b = gainOf('B'); if (a == null || b == null) return;
  const diff = ab.cur === 'A' ? a - b : b - a, i = ed.findIndex(b => b.category === 'NAM' && !b.off);
  if (i < 0) return say(tl`A versão ${ab.cur} está ${br(Math.abs(diff))} dB mais ${diff > 0 ? tl('alta') : tl('baixa')}. Sem NAM não há knob em dB para igualar sozinho: ajuste o volume do amp ou da caixa.`);
  const p = modelOf(ed[i]).params.find(p => p.i === 1), want = val(ed[i], p) - diff, v = snap(p, want);
  setKnob(i, p, v); record();
  say(tl`Output do NAM em ${br(v)} dB na versão ${ab.cur}.` + (Math.abs(want - v) > .5 ? tl(' Chegou ao limite do knob; ainda sobra diferença.') : ''));
}

/* ---------- desenho do equipamento ---------- */
const lum = h => { const n = parseInt(h.length === 4 ? h.slice(1).replace(/./g, '$&$&') : h.slice(1), 16); return (.299 * (n >> 16) + .587 * (n >> 8 & 255) + .114 * (n & 255)) / 255 };
const ink = h => lum(h) > .52 ? '#17140f' : '#f6f1e6';
const ctl = new Map();          // "i.p" -> funcoes que repintam
function paint(i, p) { for (const f of ctl.get(i + '.' + p.i) || []) f(); if (view === i) info() }
function control(i, p, near, kind) {
  const b = ed[i], lb = el('span', {className: 'lb', textContent: p.name}), vl = el('span', {className: 'vl'});
  if (kind === 't') {
    const n = p.max - p.min + 1, sw = el('span', {className: 'sw'}, ...Array.from({length: n}, () => el('i')));
    const e = el(near ? 'button' : 'div', {className: 't', title: p.name}, sw, lb, vl);
    const f = () => { const v = val(ed[i], p) - p.min; [...sw.children].forEach((x, j) => x.classList.toggle('on', j === v)); vl.textContent = fmt(b, p, v + p.min); if (near) e.setAttribute('aria-label', `${p.name}: ${vl.textContent}`) };
    if (near) e.onclick = () => setKnob(i, p, (val(ed[i], p) - p.min + 1) % n + p.min);
    return reg(i, p, f, e);
  }
  const e = el('div', {className: kind}, ...(kind === 'f' ? [vl, el('span', {className: 'tr'}, el('i')), lb] : [el('span', {className: 'ring'}), el('span', {className: 'cap'}), lb, vl]));
  const f = () => { const v = val(ed[i], p); e.style.setProperty('--f', toF(p, v)); e.classList.toggle('mod', v !== p.def); vl.textContent = fmt(b, p, v); if (near) { e.setAttribute('aria-valuenow', v); e.setAttribute('aria-valuetext', vl.textContent) } };
  if (near) {
    Object.assign(e, {tabIndex: 0, role: 'slider', title: tl`${p.name}: arraste para cima ou para baixo; Shift = fino; duplo clique = padrão; clique no número para digitar`});
    e.setAttribute('aria-label', p.name); e.setAttribute('aria-valuemin', p.min); e.setAttribute('aria-valuemax', p.max); if (kind === 'f') e.setAttribute('aria-orientation', 'vertical');
    const F = () => toF(p, val(ed[i], p)), nudge = d => { const v = val(ed[i], p), w = fromF(p, clamp(F() + d, 0, 1)); setKnob(i, p, w === v ? v + Math.sign(d) * (p.step || 1) : w) };
    e.onpointerdown = ev => {
      if (ev.target === vl || ev.target.tagName === 'INPUT') return;
      e.setPointerCapture(ev.pointerId); let y = ev.clientY, f0 = F(); const H = kind === 'f' ? e.querySelector('.tr').offsetHeight : 190;
      e.onpointermove = m => { f0 = clamp(f0 + (y - m.clientY) / H * (m.shiftKey ? .15 : 1), 0, 1); y = m.clientY; setKnob(i, p, fromF(p, f0)) };
      e.onpointerup = e.onpointercancel = () => { e.onpointermove = null; record() };
    };
    e.addEventListener('wheel', ev => { ev.preventDefault(); nudge(-Math.sign(ev.deltaY) * (ev.shiftKey ? .004 : .02)) }, {passive: false});
    e.ondblclick = ev => { if (ev.target !== vl) setKnob(i, p, p.def) };
    e.onkeydown = ev => {
      if (ev.target !== e) return; const d = {ArrowUp: .01, ArrowDown: -.01, PageUp: .1, PageDown: -.1}[ev.key];
      if (d) nudge(d); else if (ev.key === 'Home') setKnob(i, p, p.min); else if (ev.key === 'End') setKnob(i, p, p.max); else if (ev.key === 'Delete') setKnob(i, p, p.def); else if (ev.key === 'Enter') type(); else return;
      ev.preventDefault(); ev.stopPropagation();
    };
    const type = () => {
      if (e.querySelector('input')) return; const q = el('input', {type: 'text', value: String(+val(ed[i], p).toFixed(2)).replace('.', EN_ON ? '.' : ',')}); q.setAttribute('aria-label', tl`${p.name}, valor exato`);
      let done = false; const end = ok => { if (done) return; done = true; const v = langNum(q.value); q.remove(); if (ok && Number.isFinite(v)) { setKnob(i, p, v); record() } e.focus() };
      q.onkeydown = k => { k.stopPropagation(); if (k.key === 'Enter') end(true); if (k.key === 'Escape') end(false) }; q.onblur = () => end(true); e.append(q); q.select();
    };
    vl.style.cursor = 'text'; vl.onclick = type;
  }
  return reg(i, p, f, e);
}
function reg(i, p, f, e) { const k = i + '.' + p.i; if (!ctl.has(k)) ctl.set(k, []); ctl.get(k).push(f); f(); return e }

function gear(i, near, stacked) {
  const b = ed[i], m = modelOf(b), L = gearLook(b.category, m), ps = m.params, name = el('div', {className: 'nm'}, el('span', {textContent: title(b)}));
  const bands = ps.filter(isBand), rest = ps.filter(p => !isBand(p)).sort((x, y) => isSwitch(x) - isSwitch(y));
  const panel = max => { const n = rest.length, cols = n <= max ? n : Math.min(max, Math.ceil(n / Math.ceil(n / max))); const e = el('div', {className: 'panel'}, ...rest.map(p => control(i, p, near, isSwitch(p) ? 't' : 'k'))); e.style.setProperty('--cols', Math.max(1, cols)); return e };
  const power = cls => { const s = el('button', {className: cls, title: b.off ? tl('Ligar') : tl('Desligar (bypass)'), onclick: e => { e.stopPropagation(); toggle(i) }}); s.setAttribute('aria-label', `${title(b)}: ${b.off ? tl('ligar') : tl('desligar')}`); s.setAttribute('aria-pressed', !b.off); if (!near) s.tabIndex = -1; return s };
  let g;
  if (L.kind === 'pedal') {
    const n = rest.length, max = L.shape === 'boss' || L.shape === 'mxr' || L.shape === 'box' ? (n <= 4 ? 2 + (n === 3) : n <= 9 ? 3 : n <= 12 ? 4 : 6) : n <= 8 ? 4 : 6;
    const deco = {tape: 2, tank: 0, plate: 0}[L.shape];
    g = el('div', {className: `pd ${L.shape}`}, ...(deco != null ? [el('div', {className: 'deco'}, ...Array.from({length: deco}, () => el('i')))] : []),
      ...(bands.length ? [el('div', {className: 'bands'}, ...bands.map(p => control(i, p, near, 'f')))] : []), panel(max), el('div', {className: 'bot'}, name, el('span', {className: 'led'}), power('fs')));
    for (const [k, v] of Object.entries({body: L.body, accent: L.accent, ink2: ink(L.body), onacc: ink(L.accent)})) g.style.setProperty('--' + k, v);
  } else if (L.kind === 'amp') {
    const combo = L.combo && !stacked, txt = m.name + ' ' + (m.based_on || '');
    g = el('div', {className: `am${combo ? ' combo' : ''} ${/Tweed|Vox|AC30|AC15|5F\d|Fender/i.test(txt) ? 'chicken' : /Marsh|JTM|JCM|Plexi/i.test(txt) ? 'gold' : ''}`},
      el('div', {className: 'front'}, panel(8), el('span', {className: 'jewel'}), power('stby')),
      el('div', {className: 'grl'}, ...(combo ? [el('span', {className: 'spk'})] : []), el('div', {className: 'plateid'}, el('span', {textContent: (L.capture ? L.capture + ' · ' : '') + title(b)}))));
    for (const [k, v] of Object.entries({tolex: L.tolex, panelc: L.panel, grille: L.grille, ink2: ink(L.panel)})) g.style.setProperty('--' + k, v);
  } else {
    const n = L.speakers, cols = n === 1 ? 1 : 2, rows = Math.max(1, Math.ceil(n / cols)), pos = ps.find(p => p.name === 'Position'), grl = el('div', {className: 'grl'}, ...Array.from({length: n}, () => el('span', {className: 'spk'})));
    grl.style.setProperty('--sc', cols); grl.style.setProperty('--sd', (n === 1 ? 18 + L.inches / 3 : 11 + L.inches / 3) + 'em');
    if (ps.some(p => p.name === 'Mic Type')) {
      const mic = el(near && pos ? 'button' : 'span', {className: 'mic', title: tl('Arraste o microfone: muda Position')}); mic.setAttribute('aria-label', tl('Posição do microfone'));
      mic.style.setProperty('--my', 50 / rows); const c = 50 / cols, span = c * .72;
      const f = () => mic.style.setProperty('--mx', c + (pos ? (val(ed[i], pos) - pos.min) / (pos.max - pos.min) : 0) * span);
      if (near && pos) {
        mic.onpointerdown = ev => { mic.setPointerCapture(ev.pointerId); const r = grl.getBoundingClientRect(); mic.onpointermove = m => setKnob(i, pos, pos.min + clamp(((m.clientX - r.left) / r.width * 100 - c) / span, 0, 1) * (pos.max - pos.min)); mic.onpointerup = () => { mic.onpointermove = null; record() } };
        mic.onkeydown = ev => { const d = {ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1}[ev.key]; if (d) { ev.preventDefault(); ev.stopPropagation(); setKnob(i, pos, val(ed[i], pos) + d) } };
      }
      grl.append(pos ? reg(i, pos, f, mic) : (f(), mic));
    }
    g = el('div', {className: 'cb'}, grl, el('div', {className: 'strip'}, name, panel(6), power('stby')));
    g.style.setProperty('--tolex', L.tolex); g.style.setProperty('--grille', L.grille);
  }
  g.classList.add('g'); g.classList.toggle('off', !!b.off); g.dataset.i = i; if (!near) for (const x of g.querySelectorAll('.k,.t,.f')) x.setAttribute('aria-hidden', true);
  return g;
}

/* ---------- a sala ---------- */
function stations() { const out = []; for (let i = 0; i < ed.length; i++) { if (HEAD.includes(ed[i].category) && BOX.includes(ed[i + 1]?.category)) { out.push([i, i + 1]); i++ } else out.push([i]) } return out }
function draw() {
  if ($('sala').hidden) return; ctl.clear(); bar();
  const row = $('rrow'); $('room').classList.toggle('near', view != null);
  if (!ed?.length) {
    view = null; $('room').classList.remove('near'); $('rnear').hidden = true; $('rstrip').hidden = true; $('rwire').replaceChildren(); closeDrawers();
    const b = (t, f, pri) => el('button', {className: pri ? 'pri' : '', textContent: t, onclick: f});
    row.replaceChildren(el('div', {className: 'rempty'}, ...(ed ? [el('p', {textContent: tl('A sala está vazia. Comece pelo amp e depois ponha a caixa e os pedais.')}), b(tl('Pôr um amp'), () => shop(null, 0, 'AMP'), 1)]
      : [el('h2', {textContent: tl('Qual timbre vai para a sala?')}), el('div', {className: 'row'}, b(tl('Abrir um patch ou timbre'), () => openBox(), 1), b(tl('Clonar de um vídeo'), () => tab('clonar')), b(tl('Montar do zero'), () => newBox()))]))); return;
  }
  const gap = at => { const g = el('button', {className: 'gap', textContent: '+', title: tl('Adicionar aqui'), onclick: () => shop(null, at)}); g.setAttribute('aria-label', tl`Adicionar equipamento na posição ${at + 1}`); g.dataset.at = at; return g };
  row.replaceChildren(gap(0), ...stations().flatMap(s => {
    const e = el('div', {className: 'st', tabIndex: 0, role: 'button'}, el('span', {className: 'tag', textContent: s.map(i => title(ed[i])).join(' + ')}), ...s.map(i => gear(i, false, s.length > 1)));
    e.setAttribute('aria-label', tl`${s.map(i => title(ed[i])).join(tl(' e '))}: chegar perto`); e._s = s; drag(e); return [e, gap(s.at(-1) + 1)];
  }));
  strip(); near(); fit(); if (view != null) row.querySelector(`.g[data-i="${view}"]`).style.visibility = 'hidden'; if (!$('rtune').hidden) tunePanel(true); if (!$('rfin').hidden) finSoon();
}
function near() {
  const on = view != null; $('rnear').hidden = !on; if (!on) return $('rhero').replaceChildren();
  $('rhero').replaceChildren(gear(view, true, HEAD.includes(ed[view].category) && BOX.includes(ed[view + 1]?.category)));
  $('rprev').disabled = view === 0; $('rnext').disabled = view === ed.length - 1; info();
}
function fit() {
  if ($('sala').hidden || !ed?.length) return; const R = $('room'), row = $('rrow'), W = row.clientWidth, C = getComputedStyle(row), H = R.clientHeight - parseFloat(C.paddingTop) - parseFloat(C.paddingBottom); if (!W) return;
  R.style.setProperty('--u', 10); const st = [...row.querySelectorAll('.st')], w = st.reduce((a, e) => a + e.offsetWidth, 0) + 32 * (st.length + 1), h = Math.max(...st.map(e => e.offsetHeight));
  R.style.setProperty('--u', clamp(Math.min(10 * (W - 150 - 10 * (st.length + 1)) / w, 10 * H * .94 / h), 3.4, 15).toFixed(2));
  const g = $('rhero').firstChild; if (g) { g.style.setProperty('--nu', 10); const X = $('rhero'); g.style.setProperty('--nu', clamp(Math.min(10 * (X.clientWidth - 30) / g.offsetWidth, 10 * (X.clientHeight - 56) / g.offsetHeight), 7, 25).toFixed(2)) }
  wires();
}
function wires() {
  const R = $('room').getBoundingClientRect(), base = R.height - parseFloat(getComputedStyle($('rrow')).paddingBottom) + 4, pts = [[40, base]];
  for (const e of $('rrow').querySelectorAll('.st')) { const r = e.lastChild.getBoundingClientRect(), y = r.bottom - R.top - Math.min(r.height * .3, 70); pts.push([r.left - R.left + 8, y], [r.right - R.left - 8, y]) }
  pts.push([R.width - 40, base]); const on = !!listening(); let h = '';
  for (let i = 0; i < pts.length; i += 2) { const [a, b] = [pts[i], pts[i + 1]], d = Math.max(24, Math.abs(b[0] - a[0]) * .35), y = Math.max(a[1], b[1]) + d * .7, p = `M${a} C${a[0] + d * .6},${y} ${b[0] - d * .6},${y} ${b}`; h += `<path d="${p}" stroke="#0a0706" stroke-width="7"/><path d="${p}" stroke="${on ? '#ffb340' : '#5a5048'}" stroke-width="2.4"/>` }
  $('rwire').innerHTML = h;
}
const DSP = $('rdsp');
function strip() {
  const box = $('rstrip'), left = box.querySelector('.chain')?.scrollLeft || 0, bt = (t, title, f, on) => { const b = el('button', {textContent: t, title, onclick: f}); if (on != null) b.setAttribute('aria-pressed', on); return b }; box.hidden = false;
  const chain = el('div', {className: 'chain'}, ...ed.map((b, i) => {
    const c = el('button', {className: 'c' + (b.off ? ' off' : ''), title: `${CATN[b.category] || b.category}: ${title(b)}`, onclick: () => walk(i)}, svg(b.category, modelOf(b), 30), el('span', {textContent: title(b)})); if (view === i) c.setAttribute('aria-current', true); return c;
  }));
  const add = bt(tl('+ Adicionar'), '', () => shop(null, view != null ? view + 1 : ed.length)); add.disabled = ed.length >= 12;
  box.replaceChildren(chain, el('div', {className: 'acts'}, ...(view != null ? [bt(tl('Ver a sala toda'), 'Esc', () => walk(null))] : []), add, DSP,
    ...(planOf()?.analysis ? [bt(tl('Da gravação'), tl('O que foi medido na música, e como chegar mais perto dela'), () => songPanel($('rsong').hidden), !$('rsong').hidden), bt(tl('Dar acabamento'), tl('Gate, compressor, cortes e o que mais completa este timbre'), () => finPanel($('rfin').hidden), !$('rfin').hidden)] : []), bt(tl('Ajuste fino'), tl('Diga o que falta no som e deixe a medição girar os knobs'), () => tunePanel($('rtune').hidden), !$('rtune').hidden)));
  const c = chain.querySelector('[aria-current]'); chain.scrollLeft = c ? clamp(left, c.offsetLeft - chain.offsetLeft + c.offsetWidth - chain.clientWidth + 20, c.offsetLeft - chain.offsetLeft - 20) : left;
}
/* ---------- movimento: tudo parte do que esta na tela agora, entao da para mudar de ideia no meio ---------- */
onframe = () => { if (!$('sala').hidden && view == null && ed?.length) wires() };
const far = k => $('rrow').querySelector(`.g[data-i="${k}"]`), hero = () => $('rhero').querySelector('.g:not(.ghost)');
const landing = () => { if (!$('rhero').querySelector('.ghost')) $('rhero').classList.remove('fly') };
/* muda o layout e faz cada equipamento deslizar de onde estava (o bloco e o mesmo objeto antes e depois) */
function glide(f, held) {
  if (!ed) return f();
  const at = new Map([...$('rrow').querySelectorAll('.st')].map(e => [ed[e._s[0]], [e.getBoundingClientRect(), e]])), h = hero(), hb = h && ed[view], hr = h?.getBoundingClientRect(); f(); if (!ed) return;
  if (view == null) for (const e of $('rrow').querySelectorAll('.st')) {
    const o = at.get(ed[e._s[0]]); if (!o) { spring(e, {o: 1, s: 1}, {from: {o: 0, s: .9}}); continue } const old = o[1], mine = old === held?.e; if (old === e) put(e, REST);
    const b = e.getBoundingClientRect(); if (Math.abs(b.left - o[0].left) > .5 || Math.abs(b.top - o[0].top) > .5 || Math.abs(b.width - o[0].width) > .5) flyFrom(e, o[0], mine ? {damping: held.fast ? .8 : 1, response: .38, velocity: held.v} : {response: .38});
  } else if (hb && ed[view] === hb) { const n = hero(); if (n === h) put(n, REST); $('rhero').classList.add('fly'); flyFrom(n, hr, {response: .38, done: landing}) }
}
/* chegar perto / voltar: o proprio equipamento cresce na tela e volta para o mesmo lugar, mesmo se voce desistir no caminho */
function walk(i) {
  if (i === view) return; const was = view, old = was != null ? hero() : null, g = was == null ? far(i) : old, r = g?.getBoundingClientRect(), m = g && springs.get(g), v = m ? {x: m.vel.x, y: m.vel.y} : {}; view = i; draw(); const box = $('rhero');
  if (i == null) { const n = far(was); if (n && r) { const mine = n.closest('.st'); for (const e of $('rrow').querySelectorAll('.st')) if (e !== mine) spring(e, {o: 1}, {from: {o: 0}, response: .3}); mine.style.zIndex = 4; flyFrom(n, r, {response: .36, velocity: v, done: () => mine.style.zIndex = ''}) } return }
  const n = hero(), dir = i > was ? 1 : -1; box.classList.add('fly');
  if (was == null) { if (r) flyFrom(n, r, {response: .38, done: landing}); if (!$('room').classList.contains('tuning')) spring($('rinfo'), {x: 0, o: 1}, {from: {x: 60, o: 0}, response: .38}); return }
  const far2 = box.clientWidth * .45; if (old) { old.classList.add('ghost'); box.append(old); spring(old, {x: -dir * far2, o: 0, s: .9}, {response: .32, done: () => { old.remove(); landing() }}) } spring(n, {x: 0, o: 1, s: 1}, {from: {x: dir * far2, o: 0, s: .9}, response: .36, done: landing});
}
$('rhero').onclick = e => { if (e.target === $('rhero')) walk(null) };
/* gavetas da direita: entram e saem pelo mesmo lado; a fileira se ajeita junto */
const DRAWERS = ['rtune', 'rsong', 'rfin'], only = id => { for (const x of DRAWERS) if (x !== id) { if (x === 'rsong') $('refau').pause(); slide($(x), false) } };
function slide(box, open) {
  const tuning = open || DRAWERS.some(x => $(x) !== box && !$(x).hidden), R = $('room'); if (box.hidden === !open && R.classList.contains('tuning') === tuning) return;
  const fresh = box.hidden && !box.classList.contains('bye'); glide(() => { box.hidden = !open; R.classList.toggle('tuning', tuning); fit() }); const away = {x: 400, o: calm.matches ? 0 : 1};
  if (open) { box.classList.remove('bye'); spring(box, {x: 0, o: 1}, {...(fresh ? {from: away} : {}), response: .36}) } else { box.classList.add('bye'); spring(box, away, {response: .3, done: () => box.classList.remove('bye')}) } if (ed?.length) strip();
}
function toggle(i) { if (ed[i].off) delete ed[i].off; else ed[i].off = true; commit() }
function move(s, at, held) {      // tira o trecho [a..z] e poe antes de `at` (indice de antes de tirar)
  const a = s[0], n = s.length; if (at >= a && at <= a + n) return false; glide(() => { const cut = ed.splice(a, n); for (const b of cut) delete b.slot; ed.splice(at > a ? at - n : at, 0, ...cut); commit() }, held); return true;
}
function step(d) { const i = view, j = i + d; if (j < 0 || j >= ed.length) return; [ed[i], ed[j]] = [ed[j], ed[i]]; [ed[i].slot, ed[j].slot] = [ed[j].slot, ed[i].slot]; view = j; commit() }
/* arrastar: o pedal fica sob o dedo; ao soltar, vai para onde o gesto apontava, com a velocidade da mao */
function drag(e) {
  e.onpointerdown = ev => {
    if (ev.button || ev.target.closest('.fs,.stby')) return; const now = springs.get(e)?.cur || REST, ox = now.x, oy = now.y, x0 = ev.clientX, y0 = ev.clientY, hit = ev.target.closest('.g'), hand = trail(); let on = false, to = null; hand.add(ev);
    e.setPointerCapture(ev.pointerId); const gaps = [...$('rrow').querySelectorAll('.gap')], aim = x => gaps.reduce((b, g) => { const r = g.getBoundingClientRect(), d = Math.abs(r.left + r.width / 2 - x); return !b || d < b[0] ? [d, g] : b }, null)[1];
    e.onpointermove = m => {
      hand.add(m); const dx = m.clientX - x0, dy = m.clientY - y0; if (!on && Math.hypot(dx, dy) < 9) return; on = true; e.classList.add('drag');
      const y = oy + dy; put(e, {x: ox + dx, y: y > 0 ? rubber(y, 160) : y}); to = aim(m.clientX); gaps.forEach(g => g.classList.toggle('drop', g === to)); wires();
    };
    const end = (ok, up) => {
      e.onpointermove = e.onpointerup = e.onpointercancel = null; to?.classList.remove('drop'); if (ok && !on) return walk(+(hit?.dataset.i ?? e._s[0]));
      const v = hand.v(up.timeStamp), fast = Math.hypot(v.x, v.y) > 350, t = ok && aim(up.clientX + clamp(project(v.x), -420, 420)); if (!t || !move(e._s, +t.dataset.at, {e, v, fast})) spring(e, {x: 0, y: 0, s: 1}, {velocity: v, damping: fast ? .8 : 1, response: .36}); e.classList.remove('drag');
    };
    e.onpointerup = u => end(true, u); e.onpointercancel = u => end(false, u);
  };
  e.onkeydown = ev => { if (ev.target !== e) return; if (ev.key === 'Enter') { ev.preventDefault(); walk(e._s[0]) } if (ev.key === ' ') { ev.preventDefault(); ev.stopPropagation(); toggle(e._s[0]) } };
}

/* ---------- painel do equipamento ---------- */
const noteMs = n => bpm ? 60000 / bpm * NOTE[n] : NaN;
const times = b => b.category === 'DLY' ? modelOf(b).params.filter(p => /^Time( [LR\d])?$/.test(p.name)) : [];
function nearest(ms) { if (!bpm) return null; const n = Object.keys(NOTE).reduce((a, k) => Math.abs(Math.log(ms / noteMs(k))) < Math.abs(Math.log(ms / noteMs(a))) ? k : a), off = 100 * (ms / noteMs(n) - 1); return Math.abs(off) > 6 ? null : {n, off} }
function setNote(i, p, n) {
  const b = ed[i], ms = noteMs(n); if (ms > p.max || ms < p.min) return say(tl`Com ${br(bpm)} BPM essa figura dá ${br(ms, 0)} ms, fora do alcance deste delay.`, 1);
  const put = (p, v) => { const k = b.knobs.find(k => k.index === p.i); if (k) k.value = v; else b.knobs.push({index: p.i, name: p.name, value: v}) };
  put(p, snap(p, ms)); (b.sync ??= {})[p.i] = n;
  const who = p.name.slice(5), s = modelOf(b).params.find(q => [who ? `${who} Sync` : 'Sync', `${p.name} Sync`].includes(q.name)); if (s && val(b, s)) put(s, 0);     // o Sync da pedaleira usaria outro andamento
  commit();
}
function info() {
  const i = view, b = ed[i], m = modelOf(b), out = [el('div', {}, el('p', {className: 'hint', textContent: CATN[b.category] || b.category}), el('h2', {textContent: title(b)})), ...(short(m.based_on) && b.category !== 'NAM' ? [el('p', {className: 'hint', textContent: short(m.based_on)})] : [])];
  out.push(el('div', {className: 'acts'}, el('button', {className: b.off ? 'pri' : '', textContent: b.off ? tl('Ligar') : tl('Desligar'), title: tl('Barra de espaço'), onclick: () => toggle(i)}), el('button', {textContent: tl('Trocar…'), onclick: () => shop(i)}),
    el('button', {textContent: tl('← Antes'), title: tl('Alt + seta'), disabled: !i, onclick: () => step(-1)}), el('button', {textContent: tl('Depois →'), title: tl('Alt + seta'), disabled: i === ed.length - 1, onclick: () => step(1)}),
    el('button', {textContent: tl('Voltar ao padrão'), disabled: !b.knobs.length, onclick: () => { b.knobs = []; delete b.sync; commit() }}), el('button', {textContent: tl('Remover'), className: 'danger', onclick: () => { const b = ed[i]; ed.splice(i, 1); view = null; commit(); say(tl`${title(b)} saiu da corrente. Ctrl+Z traz de volta.`) }})));
  if (b.category === 'NAM') {
    const c = m.nam; if (!c) out.push(el('p', {className: 'warn', textContent: tl('Slot sem NAM conhecido. Leia a pedaleira na tela NAM.')}));
    else {
      if (c.calibrated) out.push(el('p', {className: 'okk', textContent: tl`Captura calibrada (${br(c.input_dbu)} dBu): Input sugerido ${br(c.input)} dB.`}));
      for (const w of c.warn) out.push(el('p', {className: 'warn', textContent: ts(w)}));
      if (c.output != null) { const p = m.params.find(p => p.i === 1), now = p ? val(b, p) : 0; out.push(Math.abs(now - c.output) < .15 ? el('p', {className: 'okk', textContent: tl`Output nivelado com os outros NAM (${c.output_src === 'medido' ? tl('medido na sua pedaleira') : tl('pelo arquivo')}).`}) : el('button', {textContent: tl`Nivelar com os outros NAM: Output ${br(c.output)} dB`, onclick: () => { applyCard(b, c); commit() }})) }
      out.push(el('p', {className: 'hint', textContent: c.full_rig === true ? tl('Já tem caixa: não precisa de CAB nem IR.') : c.full_rig === false ? tl('Só o amp: use uma caixa ou IR depois.') : tl('Não sei se já tem caixa. Se soar abafado com CAB, desligue o CAB.')}));
      if (!ed.slice(0, i).some(x => !x.off)) out.push(el('div', {}, el('h3', {textContent: tl('Chega no modelo')}), el('div', {className: 'bar'}, el('i', {id: 'nin'})), el('p', {className: 'hint', id: 'nintx', textContent: tl('Toque para ver o nível.')})));
    }
  }
  for (const p of times(b)) {
    const ms = val(b, p), sy = synced(b, p), n = sy ? null : nearest(ms), tag = sy ? null : b.sync?.[p.i];
    out.push(el('div', {}, el('h3', {textContent: sy ? tl`${p.name === 'Time' ? tl('Eco') : p.name}: no andamento da pedaleira (Sync)` : `${p.name === 'Time' ? tl('Eco') : p.name}: ${br(ms, 0)} ms` + (tag ? ` = ${noteName(tag)}` : n ? ` ≈ ${noteName(n.n)} (${n.off > 0 ? '+' : ''}${br(n.off)}%)` : '')}),
      bpm ? el('div', {className: 'notes'}, ...Object.keys(NOTE).map(k => { const x = el('button', {textContent: k, title: `${noteName(k)}: ${br(noteMs(k), 0)} ms`, onclick: () => setNote(i, p, k)}); x.setAttribute('aria-pressed', tag === k); return x })) : el('button', {textContent: tl('Definir o BPM para usar notas…'), onclick: e => tempo(e.currentTarget)})));
  }
  out.push(...sceneInfo(b));
  if (b.why) out.push(el('div', {}, el('h3', {textContent: tl('Por que está aqui')}), el('p', {className: 'hint', textContent: ts(b.why) + (b.confidence != null ? tl` (confiança ${br(b.confidence, 2)})` : '')})));
  $('rinfo').replaceChildren(...out);
}
/* patch da pedaleira: a Sala mostra a cena 1; diz o que as outras cenas tem de diferente neste bloco.
   Cena com ajuste proprio fica como esta ao salvar; as outras acompanham a cena 1 (planos antigos nao dizem quais: compara os valores) */
const ownOf = (v, own) => own || v.flatMap((x, i) => x !== v[0] ? [i + 1] : []), inWords = a => a.length < 2 ? `${a}` : a.slice(0, -1).join(', ') + tl(' e ') + a.at(-1), sceneN = a => (a.length > 1 ? tl('nas cenas ') : tl('na cena ')) + inWords(a);
function sceneInfo(b) {
  const s = planOf()?.source, a = s?.blocks.find(a => a.slot === b.slot && a.category === b.category && a.model === b.model); if (!a) return [];
  const on = s.powers.map(r => r[a.slot]), ps = modelOf(b).params, ks = Object.entries(a.scenes || {}).map(([i, v]) => [ps.find(p => p.i === +i), v]).filter(x => x[0]), out = [];
  const onOwn = ownOf(on, a.own_on), knob = (a.exp || []).map(i => ps.find(p => p.i === i)?.name).filter(Boolean), ride = knob.length ? [el('div', {}, el('h3', {textContent: tl('Pedal de expressão')}), el('p', {className: 'hint', textContent: tl`${knob.join(', ')} está no pedal de expressão. Aqui aparece o valor salvo no patch; quem manda no som é a posição do pedal.`}))] : [];
  if (!ks.length && new Set(on).size === 1) return ride;
  if (new Set(on).size > 1) out.push(el('p', {className: 'hint'}, tl('Ligado nas cenas: '), el('b', {textContent: on.flatMap((v, i) => v ? [i + 1] : []).join(', ') || tl('nenhuma')}), onOwn.length ? tl`. Ligar ou desligar aqui não mexe ${sceneN(onOwn)}, que ${onOwn.length > 1 ? tl('têm') : tl('tem')} ajuste próprio.` : '.'));
  if (ks.length) out.push(el('table', {className: 'scenes'}, el('tr', {}, el('th'), ...[1, 2, 3, 4, 5].map(n => el('th', {textContent: n}))), ...ks.slice(0, 8).map(([p, v]) => el('tr', {}, el('td', {textContent: p.name}), ...v.map(x => el('td', {className: x !== v[0] ? 'dif' : '', textContent: isSwitch(p) ? fmt({...b, knobs: []}, p, x) : br(x)}))))),
    el('p', {className: 'hint', textContent: tl('Girar um destes knobs muda a cena 1 e as que têm o mesmo valor dela. As destacadas têm valor próprio e ficam como estão.')}));
  return [...ride, el('div', {}, el('h3', {textContent: tl('Muda por cena')}), ...out)];
}
function applyCard(b, c) { const put = (i, name, v) => { const k = b.knobs.find(k => k.index === i); if (k) k.value = v; else b.knobs.push({index: i, name, value: v}) }; if (c.calibrated) put(0, 'Input', c.input); if (c.output != null) put(1, 'Output', c.output) }

/* ---------- escolher equipamento ---------- */
function shop(i, at, start) {
  if (!CAT) return; if (i == null && ed.length >= 12) return say(tl('A Ampero tem 12 blocos por patch.'), 1);
  const cur = i != null ? ed[i] : null; let c = cur?.category || start || 'DRV';
  const q = el('input', {type: 'text', className: 'grow', placeholder: tl('Buscar por nome ou equipamento real (Tube Screamer, AC30…)')}), cats = el('div', {className: 'cats'}), gr = el('div', {className: 'gr'});
  const take = (c, m) => {
    d.close(); const b = {category: c, model: m.name, knobs: []}; if (m.nam) applyCard(b, m.nam);
    if (cur) { if (cur.category === c && cur.model === m.name) return; if (cur.off) b.off = true; b.slot = cur.slot; ed[i] = b; commit() } else if (view == null) glide(() => { ed.splice(at, 0, b); commit() }); else { ed.splice(at, 0, b); view = at; commit() }
  };
  const fill = () => {
    const f = q.value.trim().toLowerCase(); cats.replaceChildren(...Object.keys(CATN).filter(k => CAT[k]).map(k => { const b = el('button', {textContent: CATN[k], onclick: () => { c = k; q.value = ''; fill() }}); b.setAttribute('aria-pressed', !f && k === c); return b }));
    const list = f ? Object.keys(CAT).flatMap(k => CAT[k].models.filter(m => (m.label + ' ' + m.based_on).toLowerCase().includes(f)).map(m => [k, m])) : CAT[c].models.filter(m => c !== 'NAM' || m.nam || !CAT.NAM.models.some(x => x.nam)).map(m => [c, m]);
    gr.replaceChildren(...list.slice(0, 150).map(([k, m]) => el('button', {className: cur && cur.category === k && cur.model === m.name ? 'on' : '', title: (m.based_on || '').trim(), onclick: () => take(k, m)}, svg(k, m, 46), el('b', {textContent: k === 'NAM' ? m.label.replace(/^NAM Slot (\d+): /, '$1 · ') : m.label}), el('small', {textContent: [f ? CATN[k] : '', k === 'NAM' ? '' : short(m.based_on)].filter(Boolean).join(' · ')}),
      ...(m.nam ? [el('small', {className: m.nam.calibrated ? 'cal' : '', textContent: (m.nam.calibrated ? tl('calibrado') : tl('sem calibração')) + (m.nam.full_rig ? tl(' · com caixa') : '')})] : []))));
    if (!list.length) gr.textContent = tl('Nada com esse nome.'); gr.scrollTop = 0;
  };
  const d = dialog(cur ? tl`Trocar ${title(cur)}` : tl('Adicionar'), 'shop', cats, gr); d.head.insertBefore(q, d.head.lastChild); q.setAttribute('aria-label', tl('Buscar equipamento')); q.oninput = fill; fill(); q.focus();
}

/* ---------- ajuste fino: voce diz o que falta, a pedaleira mede cada knob, o resultado vira a outra versao ---------- */
const WANT = [['grave', tl('Grave'), tl('menos peso'), tl('mais peso')], ['corpo', tl('Corpo'), tl('menos embolado'), tl('mais encorpado')], ['medio', tl('Médio'), tl('mais cavado'), tl('aparece na banda')],
  ['presenca', tl('Ataque'), tl('menos áspero'), tl('corta mais')], ['brilho', tl('Brilho'), tl('mais escuro'), tl('mais aberto')], ['saturacao', 'Drive', tl('mais limpo'), tl('mais saturado')]];
const want = {}; let tuned = null, tuneTake = null;
function tunePanel(open = !$('rtune').hidden) {
  const box = $('rtune'), busy = !!S.job; open = !!(open && ed?.length); if (open) only('rtune'); slide(box, open); if (!open) return;
  if (tuned && tuned.tone !== edTone) tuned = null;
  if (tuneTake === null) tuneTake = lib.takes[0] || '';
  const asked = WANT.some(([k]) => want[k]);
  const rows = WANT.map(([k, name, less, more]) => {
    const v = want[k] || 0, set = d => () => { want[k] = clamp(v + d, -3, 3); tunePanel(true); $('rtune').querySelector(`[data-k="${k}${d}"]`)?.focus() };
    const bt = (d, t) => { const b = el('button', {textContent: t, disabled: busy || v === 3 * d, onclick: set(d)}); b.dataset.k = k + d; b.classList.toggle('sel', v * d > 0); return b };
    return el('div', {className: 'want'}, el('span', {textContent: name}), bt(-1, less), el('b', {textContent: v > 0 ? '+' + v : v || '·'}), bt(1, more));
  });
  const sel = el('select', {disabled: busy, onchange: e => { tuneTake = e.target.value; tunePanel(true) }}, ...lib.takes.map(t => el('option', {value: t, textContent: tl('sua guitarra: ') + nice(t)})), el('option', {value: '', textContent: tl('sinal de teste (sem take)')}));
  sel.value = tuneTake; sel.setAttribute('aria-label', tl('Som usado para medir'));
  const run = (ref, take = tuneTake) => { tuned = null; post('tone/tune', {tone: edTone, blocks: ed, ...(bpm ? {bpm} : {}), goals: ref ? {} : want, ref, take, version: ab.cur}).catch(e => say(e.message, 1)) };
  const out = [el('div', {className: 'row'}, el('h2', {textContent: tl('Ajuste fino')}), el('span', {style: 'flex:1'}), el('button', {textContent: tl('Fechar'), onclick: () => tunePanel(false)})),
    el('p', {className: 'hint', textContent: tl`Diga o que falta no som. O ToneCraft mede cada knob na pedaleira, ajusta e deixa o resultado na versão ${ab.cur === 'A' ? 'B' : 'A'}, para você comparar.`}),
    ...rows, el('div', {}, el('h3', {textContent: tl('Medir com')}), sel),
    el('button', {className: 'pri', textContent: tl('Medir e ajustar'), disabled: busy || !asked, onclick: () => run(false)}),
    ...(planOf()?.analysis ? [el('button', {textContent: tl('Chegar mais perto da gravação'), disabled: busy || !pstat.on, title: pstat.on ? tl('Você toca um pouco, e o ToneCraft compara com a guitarra da música') : tl('Ligue a pedaleira'), onclick: () => playBox(tl('Depois o ToneCraft mede os knobs por uns 2 minutos, com a guitarra muda.'), take => run(true, take))})] : []),
    el('p', {className: 'hint', id: 'tuneprog', textContent: busy ? '' : tl('Leva uns 2 minutos, e a guitarra fica muda enquanto isso. Nada é salvo na pedaleira.')})];
  if (tuned && !busy) out.splice(1, 0, tuneResult(tuned));
  box.replaceChildren(...out); progress();
}
/* o que veio da musica: medidas, posicao da guitarra, avisos e a busca por reamp */
function songPanel(open) {
  const box = $('rsong'), t = toneBy(edTone), a = t?.plan.analysis; open = !!(open && a); if (open) only('rsong'); slide(box, open); if (!open) { $('refau').pause(); return }
  const g = t.plan.guitar, src = '/media/guitar/' + encodeURIComponent(edTone), p = (c, t) => el('p', {className: c, textContent: t}); if ($('refau').dataset.t !== edTone) { $('refau').dataset.t = edTone; $('refau').src = src }
  $('plan').replaceChildren(p('hint', tl('Acima, a guitarra separada da música: toque e compare de ouvido.')),
    p('', tl`Ganho ${({clean: tl('limpo'), crunch: 'crunch', drive: 'drive'})[a.gain] || a.gain} (confiança ${ts(a.gain_confidence)}), ${a.delay_ms ? tl`eco de ${br(a.delay_ms, 0)} ms` : tl('sem eco detectado')}${a.reverb?.rt60 ? tl`, reverb de ~${br(a.reverb.rt60)} s` : ''}${a.bpm ? `, ${br(a.bpm)} BPM` : ''}.`),
    ...(g ? [el('h3', {textContent: tl`Na sua ${g.guitar}: ${ts(g.voicing)}`}), ...g.notes.map(n => p('hint', ts(n)))] : []), ...(t.plan.avisos || []).filter(w => !w.startsWith('gate:')).map(w => p('warn', ts(w))),
    p('hint', tl('A análise não mede modulação (chorus, phaser, flanger), wah, o microfone exato nem o captador. Se você ouvir algo disso na música, ponha na Sala.')));
  $('nocabs').textContent = !lib.cabs ? tl('Antes da primeira vez é preciso medir as caixas e os IRs da pedaleira.') : lib.cabs_old ? tl`Os IRs da pedaleira mudaram desde a medição de ${cabsDay()}: meça de novo antes de procurar.` : tl`Caixas e IRs já medidos${lib.cabs_at ? tl` em ${cabsDay()}` : ''}: vale para todas as músicas. Só meça de novo se trocar algum IR na pedaleira.`;
  if (!$('cabs').dataset.arm) $('cabs').textContent = lib.cabs && !lib.cabs_old ? tl('Medir de novo (~4 min)') : tl('Medir caixas e IRs (~4 min)'); mres(t.plan.match);
}
const cabsDay = () => { const m = /^(\d+)\/(\d+)\/(\d+)$/.exec(lib.cabs_at || ''); return m ? langDay(+m[1], +m[2], m[3]) : lib.cabs_at };      // o servidor manda dd/mm/aaaa
const closeDrawers = () => only();
/* ---------- dar acabamento: o que a gravacao nao mostra e um patch pronto costuma ter ---------- */
let fin = null, finN = 0, finT = 0; const finSoon = () => { clearTimeout(finT); finT = setTimeout(() => $('rfin').hidden || finPanel(true), 250) };
const finFrom = () => ab.fin && ab.fin !== ab.cur && ab[ab.fin] || ed, finTo = () => ab.fin || alt(ab.cur);
async function finPanel(open = !$('rfin').hidden) {
  const box = $('rfin'); open = !!(open && ed?.length && planOf()?.analysis); if (open) only('rfin'); slide(box, open); if (!open) return;
  finDraw(); const n = ++finN, t = edTone; try { const r = await post('tone/finish', {tone: t, blocks: finFrom()}); if (n !== finN || t !== edTone) return; fin = {...r, tone: t} } catch (e) { if (n === finN) say(e.message, 1); return } if (!box.hidden) finDraw();
}
function finDraw() {
  const x = finTo(), busy = !!S.job, p = (c, t) => el('p', {className: c, textContent: t}), items = fin?.tone === edTone ? fin.items : null, rec = (items || []).filter(i => i.group === 'rec' && !i.need), keep = $('rfin').scrollTop;
  const cal = () => ask(tl('Calibrar o noise gate'), [tl('O ToneCraft toca uma nota que vai sumindo e anota em que ponto o gate fecha. Leva uns 2 minutos e só precisa ser feito uma vez.'), tl('A guitarra fica muda enquanto isso: não toque e não pise na pedaleira. Nenhum patch é mudado.')], tl('Calibrar agora')).then(ok => ok && go('tone/gatecal'));
  const hear = () => playBox(tl('Serve para saber onde termina o ruído da sua guitarra e onde começa o som.'), () => finPanel(true));
  const card = i => {
    const b = (t, f, off) => el('button', {textContent: t, disabled: busy || !!off, onclick: f}), act = i.need === 'cal' ? b(tl('Calibrar agora (~2 min)'), cal, !pstat.on) : i.need === 'take' ? b(tl('Tocar agora'), hear, !pstat.on) : b(tl('Adicionar'), () => finAdd([i.key]), i.need); act.setAttribute('aria-label', `${act.textContent}: ${ts(i.title)}`);
    return el('div', {className: 'fin'}, el('b', {textContent: ts(i.title)}), p('', ts(i.what)), p('hint', ts(i.why)), ...(i.stop ? [p('warn', ts(i.stop))] : []),
      ...(i.key === 'gate' && fin.noise && i.need !== 'cal' ? [el('p', {className: 'hint'}, tl`Ruído medido ${fin.noise.take === 'toque' ? tl('no que você tocou') : tl`no ${nice(fin.noise.take)}`}. `, el('button', {className: 'lnk', textContent: tl('Medir de novo'), disabled: busy || !pstat.on, onclick: hear}))] : []),
      el('div', {className: 'row'}, act, el('small', {className: 'mut', textContent: `${ts(i.place)} · ${i.dsp ? `DSP +${Math.round(i.dsp * 100)}%` : tl('não gasta DSP')}`})));
  };
  const part = (g, name, ...more) => { const l = (items || []).filter(i => i.group === g); return l.length ? [el('h3', {textContent: name}), ...more, ...l.map(card)] : [] };
  $('rfin').replaceChildren(el('div', {className: 'row'}, el('h2', {textContent: tl('Dar acabamento')}), el('span', {style: 'flex:1'}), el('button', {textContent: tl('Fechar'), onclick: () => finPanel(false)})),
    p('hint', ab.fin ? tl`O acabamento está na versão ${x}, e o que você adicionar entra nela. A ${alt(x)} não muda, para comparar.` : tl`O clone traz o que dá para medir na música. Isto completa o som. O que você adicionar entra na versão ${x}; a ${alt(x)} fica como está, para comparar.`),
    ...(pstat.on ? [] : [p('warn', tl('A pedaleira está desligada. Dá para adicionar assim mesmo, mas para ouvir, calibrar ou gravar ela precisa estar ligada.'))]), ...(busy ? [p('hint', ts(S.job) + '…')] : []),
    ...(!items ? [p('hint', tl('Vendo o que falta neste timbre…'))] : !items.length ? [p('okk', tl('Não falta nada: este timbre já tem tudo o que eu sugeriria.'))] : []),
    ...part('rec', tl('Recomendados'), ...(rec.length > 1 ? [el('button', {className: 'pri', textContent: tl('Adicionar os recomendados'), disabled: busy, onclick: () => finAdd((items || []).filter(i => i.group === 'rec').map(i => i.key))})] : [])), ...part('opt', tl('Opcionais'))); $('rfin').scrollTop = keep;
}
async function finAdd(keys) {
  const x = finTo(), from = finFrom(), t = edTone;
  if (!ab.fin && ab[x] && sig(ab[x]) !== sig(ed) && !await ask(tl`Trocar a versão ${x}?`, [tl`A versão ${x} tem um som diferente deste. O acabamento é feito em cima da ${ab.cur} e entra no lugar dela.`, tl`Se mudar de ideia, Ctrl+Z na versão ${x} traz de volta o que estava lá.`], tl`Trocar a ${x}`)) return;
  try {
    const r = await post('tone/finish', {tone: t, blocks: from, add: keys}); if (t !== edTone) return; const names = fin.items.filter(i => r.done.includes(i.key)).map(i => ts(i.title)), left = r.left.map(([n, why]) => tl`${ts(n)} ficou de fora: ${ts(why)}`).join(' ');
    if (r.done.length) { into(x, r.blocks); ab.fin = x; store() } fin = {...fin, ...r, tone: t}; finDraw(); say((names.length ? tl`Na versão ${x}: ${names.join(', ')}. Compare com a ${alt(x)}. ` : '') + left, !names.length);
  } catch (e) { say(e.message, 1) }
}

/* ---------- gravar voce tocando, na hora em que a medida precisa ---------- */
const PLAYJOB = 'Gravando você tocando'; let playing = null;
function playBox(after, then) {
  const t = toneBy(edTone), go1 = el('button', {className: 'pri big', textContent: tl('Gravar agora')}), txt = el('b', {textContent: ' '}), lvl = el('i'), bar1 = el('i'), err = el('p', {className: 'bad', hidden: true});
  const now = el('div', {className: 'pnow', hidden: true}, txt, el('div', {className: 'bar time'}, bar1), el('small', {className: 'mut', textContent: tl('Som da sua guitarra')}), el('div', {className: 'bar'}, lvl));
  const when = s => new Date(s * 1000).toLocaleString(LOCALE, {day: '2-digit', month: EN_ON ? 'short' : '2-digit', hour: '2-digit', minute: '2-digit', hour12: false}).replace(',', ''), opts = [...(t.played ? [['toque', tl`o que toquei para este timbre (${when(t.played)})`]] : []), ...lib.takes.map(x => [x, nice(x)])];
  const sel = el('select', {}, ...opts.map(([v, n]) => el('option', {value: v, textContent: n}))), use = el('button', {textContent: tl('Usar esta')}), old = el('div', {hidden: !opts.length}, el('h3', {textContent: tl('Ou use uma gravação que você já fez')}), el('div', {className: 'row'}, sel, use)); sel.setAttribute('aria-label', tl('Gravação já feita'));
  const au = el('audio', {controls: true, preload: 'none', src: '/media/guitar/' + encodeURIComponent(edTone)});
  const d = dialog(tl('Agora é com você'), 'play', el('div', {className: 'in'}, el('p', {textContent: tl('Toque algo parecido com a música, com a mesma guitarra e a mesma posição da chave. São 3 segundos com as mãos paradas e 12 tocando.')}),
    el('div', {}, el('h3', {textContent: tl('A guitarra da música')}), au), now, err, el('div', {className: 'row end'}, el('p', {className: 'hint', textContent: after + tl(' Grava só o som da guitarra, sem a câmera.')}), go1), old));
  playing = {d, now, txt, lvl, bar1, err, go1, use, then, tone: edTone, on: false}; const me = playing;
  d.onclose = () => { au.pause(); if (playing !== me) return; playing = null; if (me.on) post('job/cancel').catch(() => {}) };
  const done = take => { playing = null; d.close(); then(take) }; me.done = done;
  go1.onclick = async () => { err.hidden = true; go1.disabled = use.disabled = true; try { me.on = true; await post('tone/play', {tone: me.tone}); now.hidden = false } catch (e) { playFail(e.message) } };
  use.onclick = () => done(sel.value); go1.focus();
}
function playFail(m) { if (!playing) return false; const p = playing; p.on = false; p.now.hidden = true; p.go1.disabled = p.use.disabled = false; p.go1.textContent = tl('Gravar de novo'); m = ts(m).replace(/^erro: /, ''); p.err.textContent = m[0].toUpperCase() + m.slice(1) + '.'; p.err.hidden = false; say(''); return true }
function playTick(l) {
  if (!playing?.on || S.job !== PLAYJOB) return; const k = +(/^(\d+)%/.exec(S.progress || '')?.[1] ?? 0), still = k < 20, s = Math.ceil(15 * (still ? 20 - k : 100 - k) / 100);
  playing.txt.textContent = !S.progress ? tl('Preparando…') : still ? tl`Mãos paradas, sem tocar: ${s} s` : tl`Agora toque! Faltam ${s} s`; playing.now.classList.toggle('go', !still); playing.bar1.style.transform = `scaleX(${k / 100})`; playing.lvl.style.transform = `scaleX(${clamp(((l.dry ?? -180) + 60) / 60, 0, 1)})`;
}
function progress() { if (S.job && $('tuneprog')) $('tuneprog').textContent = ts(S.job) + (S.progress ? ': ' + ts(S.progress) : '…') }
function tuneResult(r) {
  const label = k => WANT.find(w => w[0] === k)?.[1] || k, box = el('div', {className: 'tres'}), sign = v => (v > 0 ? '+' : '') + br(v);
  if (!r.moves.length) { box.append(el('p', {className: 'warn', textContent: r.start < 1 && r.ref ? tl('O som já está tão perto da gravação quanto a medição consegue distinguir. Nada foi mudado.') : tl('Nenhum movimento melhorou o som nesta corrente. Nada foi mudado: tente outro amp, NAM ou caixa, ou ponha um EQ.')})); return box }
  box.append(el('h3', {textContent: tl`Resultado na versão ${r.into}`}));
  if (r.ref) box.append(el('p', {className: 'okk', textContent: tl`Distância da gravação: de ${br(r.start, 1)} para ${br(r.end, 1)} (menor é melhor).`}));
  else for (const x of r.rows.filter(x => x.asked)) box.append(el('p', {className: x.ok ? 'okk' : 'warn', textContent: x.name === 'saturacao' ? tl`Drive: ${x.ok ? tl('chegou no pedido') : tl`mudou ${br(Math.abs(x.got / x.want) * 100, 0)}% do pedido`}` : tl`${label(x.name)}: pediu ${sign(x.want)} dB, deu ${sign(x.got)} dB`}));
  if (!r.reached && !r.ref) box.append(el('p', {className: 'hint', textContent: r.edge.length ? tl`Chegou ao limite deste ajuste em ${r.edge.join(', ')}. Para ir além, troque o equipamento ou rode de novo a partir daqui.` : ed.some(b => b.category === 'EQ' && !b.off) ? tl('Os knobs desta corrente não alcançam o pedido inteiro.') : tl('Um EQ na corrente daria mais alcance.')}));
  box.append(el('h3', {textContent: tl('Knobs que mudaram')}), el('ul', {}, ...r.moves.map(m => el('li', {textContent: `${title(r.blocks.find(b => b.slot === m.slot) || {category: '', model: m.block, knobs: []})}, ${m.name}: ${br(m.from, 1)} → ${br(m.to, 1)}`}))), el('p', {className: 'hint', textContent: tl('Alterne A e B (teclas A e B). O ouvido decide.')}));
  return box;
}
function tuneDone(r) {
  if (r.tone !== edTone || !ed) return; tuned = r;
  if (r.moves.length) {
    const x = r.into = alt(r.version); if (ab.fin === r.version) ab.fin = x; else delete ab.fin;        // o acabamento acompanha o som que foi ajustado
    into(x, r.blocks);
    for (const k in want) delete want[k]; say(tl`Ajuste pronto na versão ${x}. Compare com a ${r.version}.`);
  } else say(tl('O ajuste fino não achou melhora. Nada foi mudado.'));
  tunePanel(true); $('rtune').scrollTop = 0;
}

/* ---------- barra ---------- */
function bar() {
  const l = !!listening(), h = hist[ab.cur]; $('abA').setAttribute('aria-pressed', ab.cur === 'A'); $('abB').setAttribute('aria-pressed', ab.cur === 'B'); $('rundo').disabled = !(h?.at > 0); $('rredo').disabled = !(h && h.at < h.list.length - 1);
  $('rlisten').classList.toggle('on', l); $('rlisten').lastChild.textContent = l ? tl`Ao vivo no ${S.audition.slot} · parar` : tl('Ouvir na pedaleira'); $('room').classList.toggle('live', l);
  if (document.activeElement !== $('rbpm')) $('rbpm').value = langShow(bpm); $('btempo').textContent = bpm ? `${br(bpm)} BPM` : 'BPM'; $('btempo').disabled = !ed?.length; $('rfind').hidden = !!bpm || !lib.tracks.includes(edTone + '.wav');
  const s = ed && planOf()?.source; $('rname').firstChild.textContent = ed ? toneName(edTone) : tl('Abrir um timbre'); $('rname').lastChild.textContent = ed ? toneFrom(toneBy(edTone)) : tl('patch, clonado ou do zero');
  $('rsave').disabled = !ed?.length; $('rsave').textContent = s ? tl`Salvar no ${s.patch}…` : tl('Salvar…'); for (const b of ['rlisten', 'abA', 'abB']) $(b).disabled = !ed?.length || b === 'rlisten' && !!S.job;
  const t = ed && CAT ? ed.reduce((a, b) => a + (CAT[b.category]?.dsp ?? .05), 0) : 0; DSP.className = 'dsp' + (t > 1 ? ' over' : t > .85 ? ' hot' : ''); DSP.firstElementChild.style.setProperty('--v', Math.min(100, t * 100)); DSP.lastElementChild.textContent = t > 1 ? tl`DSP ${Math.round(t * 100)}%: não cabe` : `DSP ${Math.round(t * 100)}%`;
}
function setBpm(v) { v = clamp(Math.round(v * 10) / 10, 30, 300); if (!Number.isFinite(v) || !ed) return; bpm = v; for (const b of ed) for (const p of times(b)) if (b.sync?.[p.i]) { const ms = noteMs(b.sync[p.i]), k = b.knobs.find(k => k.index === p.i); if (ms >= p.min && ms <= p.max && k) k.value = snap(p, ms); else delete b.sync[p.i] } commit() }
/* o andamento abre ao lado de quem pediu: o botao da barra ou o painel do delay */
let tempoBy = $('btempo'); const tempo = by => { tempoBy = by; $('ptempo').showPopover(); $('rbpm').focus() };
$('ptempo').addEventListener('beforetoggle', e => {
  if (e.newState !== 'open') return tempoBy = $('btempo'); const p = $('ptempo'), r = tempoBy.getBoundingClientRect(), w = 290, h = 200, mid = r.left + r.width / 2, x = clamp(mid - w / 2, 12, innerWidth - w - 12), up = r.bottom + h > innerHeight;
  Object.assign(p.style, {left: x + 'px', top: up ? 'auto' : r.bottom + 12 + 'px', bottom: up ? innerHeight - r.top + 10 + 'px' : 'auto'}); p.style.setProperty('--ox', mid - x + 'px'); p.style.setProperty('--oy', up ? '100%' : '0');
});
let rt = []; function rtap() { const n = performance.now(); if (rt.length && n - rt.at(-1) > 2200) rt = []; rt.push(n); rt = rt.slice(-9); if (rt.length > 2) setBpm(60000 / ((rt.at(-1) - rt[0]) / (rt.length - 1))) }
const listen = () => { if (listening()) return go('tone/stop'); if (!ed?.length) return say(tl('Ponha ao menos um bloco antes de ouvir.'), 1); clearTimeout(saveT); unsaved = null; whole = false; pend.clear(); go('tone/listen', clone(payload())) };
$('rlisten').onclick = listen;
/* sair da sala: salva o que falta no computador e volta para a tela de onde voce veio */
const leave = async () => { const p = planOf(), n = ed && p?.source ? delta().list.length : 0; await flush(); tab(back); if (n) say(tl`Seus ajustes no ${p.source.patch} ficaram guardados no computador. Para ficarem na pedaleira, salve o patch na Sala.`) };
$('rback').onclick = leave; $('rsave').onclick = () => saveBox(); $('rname').onclick = () => openBox(); $('songx').onclick = () => songPanel(false);
$('abA').onclick = () => pickAB('A'); $('abB').onclick = () => pickAB('B'); $('abeq').onclick = level; $('rundo').onclick = () => undo(-1); $('rredo').onclick = () => undo(1);
langField($('rbpm'), 30, 300); $('rbpm').onchange = () => { if ($('rbpm').value) setBpm(langNum($('rbpm').value)) }; $('rtap').onpointerdown = e => { e.preventDefault(); rtap() }; $('rtap').onkeydown = e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); e.stopPropagation(); rtap() } };
$('rfind').onclick = async () => { const b = $('rfind'); b.disabled = true; b.textContent = tl('Ouvindo…'); try { setBpm((await post('tempo', {track: edTone + '.wav'})).bpm) } catch (e) { say(e.message, 1) } finally { b.disabled = false; b.textContent = tl('Medir na música') } };
$('rprev').onclick = () => walk(view - 1); $('rnext').onclick = () => walk(view + 1);
addEventListener('keydown', e => {
  if ($('sala').hidden || document.querySelector('.dlg:not(.bye)') || $('ptempo').matches(':popover-open') || /INPUT|SELECT|TEXTAREA/.test(e.target.tagName) || !ed) return; const k = e.key.toLowerCase(), btn = e.target.tagName === 'BUTTON';
  if ((e.ctrlKey || e.metaKey) && k === 'z') undo(e.shiftKey ? 1 : -1); else if (e.ctrlKey || e.metaKey) return;
  else if (e.altKey && view != null && (k === 'arrowleft' || k === 'arrowright')) step(k === 'arrowleft' ? -1 : 1);
  else if (k === 'arrowleft' && view > 0) walk(view - 1); else if (k === 'arrowright' && view != null && view < ed.length - 1) walk(view + 1);
  else if (k === 'escape' && !$('rtune').hidden) tunePanel(false); else if (k === 'escape' && !$('rsong').hidden) songPanel(false); else if (k === 'escape' && !$('rfin').hidden) finPanel(false); else if (k === 'escape' && view != null) walk(null); else if (k === ' ' && view != null && !btn) toggle(view); else if (k === 'a') pickAB('A'); else if (k === 'b') pickAB('B'); else if (k === 't' && !e.repeat) rtap(); else if (k === 'o') openBox(); else return;
  e.preventDefault();
});
new ResizeObserver(() => fit()).observe($('room'));
let was = null, pk = -120, prevJob = null, resend = false, seenTune = null;
es.addEventListener('message', () => {
  const l = S.levels || {}; hear(l); playTick(l);
  // qualquer tarefa na pedaleira recarrega o patch: o timbre que estava tocando volta inteiro
  if (prevJob && !S.job) { if (!/^(Montando|Voltando|Salvando na Ampero|Abrindo o patch|Gravando você)/.test(prevJob)) resend = true; if (!$('rfin').hidden) finPanel(true); const r = S.job_result?.out?.tune; if (r && seenTune !== S.jid) { seenTune = S.jid; tuneDone(r) } else tunePanel() }
  else if (!prevJob && S.job) { tunePanel(); if (!$('rfin').hidden) finDraw() } else progress();
  prevJob = S.job; if (resend && !S.job && ed) { resend = false; if (listening()) { whole = true; pump() } } if ($('sala').hidden) return; const on = !!listening(); if (on !== was) { was = on; bar(); if (ed?.length) wires() }
  for (const [id, k] of [['vin', 'dry'], ['vout', 'wet']]) $(id).style.clipPath = `inset(${100 - clamp(((l[k] ?? -180) + 60) / 60, 0, 1) * 100}% 0 0 0)`;
  const a = gainOf('A'), b = gainOf('B'), d = a != null && b != null ? b - a : null; $('abeq').disabled = d == null || Math.abs(d) < .5;
  $('abinfo').textContent = !ab.A || !ab.B || !on ? '' : d == null ? tl('toque um pouco em A e B') : Math.abs(d) < .5 ? tl('mesmo volume') : tl`${d > 0 ? 'B' : 'A'} está ${br(Math.abs(d))} dB mais alta`;
  if (view != null && $('nin') && l.dry != null) { const p = modelOf(ed[view]).params.find(p => p.i === 0), v = l.dry + (p ? val(ed[view], p) : 0); pk = Math.max(v, pk - 1.2); $('nin').style.transform = `scaleX(${clamp((pk + 60) / 60, 0, 1)})`; $('nin').className = pk > 0 ? 'clip' : pk > -6 ? 'hot' : ''; if (pk > -60) $('nintx').textContent = `${br(pk, 0)} dBFS` + (pk > 0 ? tl(': passou do limite, baixe o Input.') : '') }
});
