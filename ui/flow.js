/* Os momentos de quem toca: mexer num patch, clonar um som, montar do zero, gravar um video. Cada um comeca e termina sozinho;
   o timbre, venha de onde vier, abre na Sala (room.js). Aqui ficam a tela inicial, Clonar, Patches e os dialogos Abrir, Novo e Gravar. */
let PT = null, song = null, songFor = 'clone', pend0 = null, saving = null;
const plain = n => (n || '').replace(/\.wav$/, '').replaceAll('_', ' ');
const trackOf = t => lib.tracks.find(x => x === t.name + '.wav');
const toneName = n => { const t = toneBy(n); return !t ? '' : t.plan.source ? `${t.plan.source.patch} · ${t.plan.source.name || tl('sem nome')}` : plain(t.plan.strategy === 'novo' ? t.plan.name : t.name) };
/* o plano so guarda os knobs mexidos e o patch lido traz todos: compara com os padroes preenchidos */
const sig = x => JSON.stringify(x.map(b => { const v = {}; for (const p of CAT && model(b.category, b.model)?.params || []) v[p.i] = Math.round(p.def * 100); for (const k of b.knobs) v[k.index] = Math.round(k.value * 100); return [b.slot, b.category, b.model, !!b.off, v] }));
const draftOf = t => !!t.plan.source && sig(t.plan.blocks) !== sig(t.plan.source.blocks);          // mexido e ainda nao gravado
const toneFrom = t => !t ? '' : t.plan.source ? (draftOf(t) ? tl('patch da Ampero, com ajustes não salvos') : t.plan.analysis ? tl`clonado de ${plain(t.name)}` : t.plan.source.read === 'backup' ? tl('patch, pelo backup') : tl('patch da Ampero'))
  : t.plan.analysis ? tl('clonado, ainda não salvo na pedaleira') : tl('do zero, ainda não salvo na pedaleira');
const icons = x => el('span', {className: 'icons'}, ...x.slice(0, 9).map(c => svg(c.category, model(c.category, c.model) || {name: c.model}, 22)));
const open1 = async n => { await flush(); setTone(n); tab('sala') };

/* ---------- caixa de dialogo ---------- */
/* nasce do botao que a abriu e volta para ele; fechar vale na hora, mesmo com a animacao no meio */
let pressed = null; document.addEventListener('pointerdown', e => pressed = e.target.closest('button'), true); document.addEventListener('keydown', () => pressed = null, true);
function dialog(name, cls, ...kids) {
  const from = document.activeElement, by = pressed?.isConnected ? pressed : from?.tagName === 'BUTTON' ? from : null, shade = el('div', {className: 'shade'}), x = el('button', {textContent: tl('Fechar')}), head = el('header', {}, el('h2', {textContent: name}), x), box = el('div', {className: 'dlg glass ' + cls}, head, ...kids), d = {box, head, locked: false, gone: false, onclose: null};
  d.close = () => {
    if (d.locked || d.gone) return; d.gone = true; document.removeEventListener('keydown', keys, true); box.classList.add('bye'); box.inert = true; shade.classList.add('bye'); d.onclose?.(); if (from?.isConnected) from.focus();
    spring(shade, {o: 0}, {response: .25, done: () => shade.remove()}); spring(box, {s: .9, o: 0}, {response: .25, done: () => box.remove()});
  };
  box.setAttribute('role', 'dialog'); box.setAttribute('aria-modal', true); box.setAttribute('aria-label', name);
  /* no documento: um botao que desliga com o foco (salvando) devolve o foco ao body, e o Esc tem de continuar valendo */
  const keys = e => {
    if (e.key === 'Escape') { e.stopPropagation(); return d.close() } if (e.key !== 'Tab') return;
    const f = [...box.querySelectorAll('button,input,select,a[href],audio')].filter(x => !x.disabled && x.offsetParent), a = document.activeElement; if (!f.length) return;
    if (e.shiftKey && a === f[0]) { e.preventDefault(); f.at(-1).focus() } else if (!box.contains(a) || !e.shiftKey && a === f.at(-1)) { e.preventDefault(); f[0].focus() }
  }; document.addEventListener('keydown', keys, true);
  shade.onclick = x.onclick = d.close; document.body.append(shade, box);
  const r = by?.getBoundingClientRect(), b = box.getBoundingClientRect(); if (r?.width) box.style.transformOrigin = `${r.left + r.width / 2 - b.left}px ${r.top + r.height / 2 - b.top}px`;
  spring(shade, {o: 1}, {from: {o: 0}, response: .3}); spring(box, {s: 1, o: 1}, {from: {s: .86, o: 0}, response: .34}); return d;
}
/* pergunta antes do que custa tempo ou nao da para desfazer */
const ask = (name, lines, yes) => new Promise(done => {
  const go = el('button', {className: 'pri', textContent: yes}), no = el('button', {textContent: tl('Agora não')}), d = dialog(name, 'ask', el('div', {className: 'in'}, ...lines.map(t => el('p', {textContent: t})), el('div', {className: 'row end'}, no, go)));
  let ok = false; d.onclose = () => done(ok); no.onclick = d.close; go.onclick = () => { ok = true; d.close() }; go.focus();
});

/* ---------- inicio ---------- */
const PIC = {video: '<svg viewBox="0 0 96 72" aria-hidden="true"><rect x="6" y="8" width="84" height="56" rx="9" fill="#2c2c31" stroke="#6a6a73" stroke-width="2"/><path d="M14 46c6-16 9-16 14 0s8 14 13-4 8-16 13 2 8 12 12 0 7-8 16-4" fill="none" stroke="#ffb340" stroke-width="3" stroke-linecap="round"/><path d="M41 22l18 11-18 11z" fill="#f5f5f7"/></svg>',
  rec: '<svg viewBox="0 0 96 72" aria-hidden="true"><rect x="33" y="4" width="32" height="64" rx="6" fill="#2c2c31" stroke="#6a6a73" stroke-width="2"/><rect x="38" y="11" width="22" height="46" rx="2" fill="#111113"/><path d="M41 50c3-9 5-9 8 0s5 6 8-3" fill="none" stroke="#ffb340" stroke-width="2.4" stroke-linecap="round"/><circle cx="49" cy="25" r="7.5" fill="#ff453a"/></svg>'};
const pic = k => { const t = document.createElement('template'); t.innerHTML = PIC[k]; return t.content.firstChild };
function home() {
  const gearPic = (...g) => el('span', {className: 'duo'}, ...g.map(([c, m]) => svg(c, model(c, m) || {name: m}, 62)));
  const card = (img, h, sub, f) => el('button', {className: 'moment', onclick: f}, el('span', {className: 'mpic'}, img), el('b', {textContent: h}), el('span', {textContent: sub}));
  /* so redesenha quando os desenhos mudam: trocar o botao embaixo do dedo perde o clique */
  if (home.cat !== CAT) home.cat = CAT, $('moments').replaceChildren(
    card(gearPic(['DRV', 'Green Drive'], ['DLY', 'Ping-Pong']), tl('Ajustar um patch'), tl('Abra um patch da Ampero, gire os knobs ouvindo e salve nele.'), () => tab('patches')),
    card(pic('video'), tl('Clonar o som de um vídeo'), tl('Escolha a música e o trecho. O timbre chega montado para você ajustar.'), () => tab('clonar')),
    card(gearPic(['AMP', 'Tweed Lux']), tl('Montar do zero'), tl('Escolha amp, caixa e pedais, e salve num slot vazio.'), () => newBox()),
    card(pic('rec'), tl('Gravar um vídeo tocando'), tl('Guitarra, backing e câmera juntos, com o som que já está na pedaleira.'), () => tab('gravar')));
  const rows = [], drafts = lib.tones.filter(draftOf), rest = lib.tones.filter(t => !draftOf(t));
  if (pstat.on) rows.push(el('div', {className: 'resume'}, el('div', {}, el('b', {textContent: tl('O patch que está tocando agora')}), el('small', {textContent: tl('Traz até os ajustes que você fez na pedaleira e ainda não salvou.')})), el('button', {textContent: tl('Abrir na Sala'), disabled: !!S.job, onclick: () => openPatch('atual')})));
  for (const t of [...drafts, ...rest].slice(0, 4)) rows.push(el('div', {className: 'resume'}, icons(t.plan.blocks), el('div', {}, el('b', {textContent: toneName(t.name)}), el('small', {className: draftOf(t) ? 'hot' : '', textContent: toneFrom(t)})), el('button', {textContent: tl('Abrir na Sala'), onclick: () => open1(t.name)})));
  if (lib.takes.length) rows.push(el('div', {className: 'resume'}, el('div', {}, el('b', {textContent: tl`Sua última gravação: ${nice(lib.takes[0])}`}), el('small', {textContent: tl('Mixe, ajuste o sincronismo e gere o vídeo.')})), el('button', {textContent: tl('Finalizar'), onclick: () => { $('take').value = lib.takes[0]; tab('final') }})));
  $('resume').replaceChildren(...(rows.length ? [el('h2', {textContent: tl('Continuar de onde parou')}), el('div', {className: 'group'}, ...rows)] : []));
}

/* ---------- clonar de um video ---------- */
function useSong(t) {
  if (songFor === 'rec') { $('track').value = t; $('track').dispatchEvent(new Event('change')); return songDlg?.close() }
  song = t; tsong(t); cloneDraw(); main_scroll();
}
function tracksDraw() {
  const rec = songFor === 'rec'; $('trackh').hidden = !lib.tracks.length;
  $('tracks').replaceChildren(...lib.tracks.map(t => { const has = !rec && toneBy(plain2(t));
    return el('div', {className: 'item track'}, el('b', {}, plain(t), ...(has ? [el('span', {className: 'badge', textContent: tl('já clonado')})] : [])),
      el('div', {className: 'row'}, ...(has ? [el('button', {textContent: tl('Abrir na Sala'), onclick: () => open1(has.name)})] : []), el('button', {className: has ? '' : 'pri', textContent: rec ? tl('Usar') : has ? tl('Clonar outro trecho') : tl('Clonar esta'), onclick: () => useSong(t)}))) }));
}
const plain2 = t => t.replace(/\.wav$/, '').replace(/[^\p{L}\p{N}_.-]+/gu, '_');
function cloneDraw() {
  if (song && !lib.tracks.includes(song)) song = null;
  $('clsong').hidden = !!song; $('clcut').hidden = !song; if (!song) return tracksDraw();
  $('clname').textContent = plain(song); const t = toneBy(plain2(song)); $('clopen').hidden = !t; $('clopen').onclick = () => open1(t.name);
}
$('clback').onclick = () => { $('tau').pause(); song = null; cloneDraw() };
/* a mesma busca serve para achar o backing sem sair de Gravar */
let songDlg = null;
$('gsong').onclick = () => { songFor = 'rec'; songDlg = dialog(tl('Escolher o backing'), 'songs', $('songbox')); songDlg.onclose = () => { ytstop(); $('clsong').append($('songbox')); songFor = 'clone'; songDlg = null }; tracksDraw(); $('q').focus() };
$('gopen').onclick = () => TONE && S.audition ? tab('sala') : pstat.on ? openPatch('atual') : openBox();

/* ---------- patches da pedaleira ---------- */
let pview = 'som', tried = null;
const linked = lab => lib.tones.find(t => t.plan.source?.patch === lab);
/* favoritos: ficam no config.json do computador e seguem o slot, nao o som */
const favs = () => lib.config.fav_patches || [], isFav = lab => favs().includes(lab);
function star(x) {
  const b = el('button', {className: 'star'}), paint = () => { const on = isFav(x.label); b.textContent = on ? '★' : '☆'; b.setAttribute('aria-pressed', on); b.title = on ? tl('Tirar dos favoritos') : tl('Marcar como favorito') }; b.setAttribute('aria-label', tl`Favorito: ${x.label} ${x.name || x.backup_name || ''}`.trim());
  b.onclick = async () => { b.disabled = true; try { lib.config.fav_patches = (await post('patch/fav', {patch: x.label, on: !isFav(x.label)})).favs } catch (e) { say(e.message, 1) } b.disabled = false; paint(); if (pview === 'fav') patchesDraw(); openBox.d?.favs() };
  paint(); return b;
}
const patchCell = (x, done) => el('div', {className: 'pcell'}, patchCard(x, done), star(x));
const noFav = tl('Nenhum favorito ainda. Clique na estrela de um patch para ele aparecer aqui.');
function patchCard(x, done) {
  const t = linked(x.label), hot = t && draftOf(t), b = el('button', {className: 'pcard' + (x.blank ? ' blank' : '') + (x.label === PT.current ? ' cur' : ''), disabled: !!S.job, onclick: () => { done?.(); x.blank ? newBox(x.label) : openPatch(x.label) }},
    el('small', {textContent: x.label + (x.label === PT.current ? tl(' · na pedaleira agora') : '')}), el('b', {textContent: x.blank ? tl('vazio') : x.name || x.backup_name || tl('sem nome')}), x.blank ? el('small', {textContent: tl('montar um aqui')}) : icons(x.chain || []));
  if (hot) b.append(el('small', {className: 'hot', textContent: tl('ajustes não salvos')})); if (pend0?.label === x.label) { b.classList.add('wait'); b.append(el('small', {className: 'hot', textContent: tl('abrindo…')})) }
  return b;
}
const patchList = (f, v) => PT.patches.filter(x => (f ? true : v === 'som' ? !x.blank : v === 'vazio' ? x.blank : v === 'fav' ? isFav(x.label) : true) && (!f || (x.label + ' ' + (x.name || x.backup_name || '')).toLowerCase().includes(f)));
function patchesDraw() {
  for (const b of ['pread', 'pbackup']) $(b).disabled = S.rec !== 'idle' || !!S.job;
  $('pnow').hidden = !pstat.on; if (!PT) { $('pinfo').textContent = S.job ? tl('Lendo a lista…') : ''; return }
  const day = d => langDay(+d.slice(6, 8), +d.slice(4, 6), d.slice(0, 4)), bk = PT.backup && /(\d{8})/.exec(PT.backup)?.[1];
  $('pinfo').textContent = PT.live ? '' : bk ? tl`Pedaleira desligada: estes são os patches do backup de ${day(bk)}. Dá para abrir e ajustar; para ouvir e salvar, ligue a Ampero.` : tl('Pedaleira desligada e nenhum backup completo ainda. Ligue a Ampero e atualize a lista.');
  const list = patchList($('pfilter').value.trim().toLowerCase(), pview); $('pgrid').replaceChildren(...list.map(x => patchCell(x))); if (!list.length) $('pgrid').textContent = pview === 'fav' && !$('pfilter').value.trim() ? noFav : tl('Nenhum patch com esse filtro.');
}
function needPatches() {        // le sozinho ao entrar, e de novo quando a pedaleira e ligada
  if (S.job || S.rec !== 'idle' || tried === !!pstat.on || PT && PT.live === !!pstat.on) return; tried = !!pstat.on; go('patches/list');
}
for (const b of $('pshow').children) b.onclick = () => { pview = b.dataset.v; for (const x of $('pshow').children) x.setAttribute('aria-pressed', x === b); patchesDraw() };
$('pfilter').oninput = patchesDraw; $('pread').onclick = () => go('patches/list'); $('pnow').onclick = () => openPatch('atual');
$('pbackup').onclick = async () => { if (await ask(tl('Fazer o backup dos 300 patches?'), [tl('Leva uns 3 minutos e fica em backups/. No fim a pedaleira volta ao patch atual.'), tl('Ajustes que você fez na pedaleira e não salvou se perdem, porque cada patch é selecionado para ser lido. Não toque nela durante o backup.')], tl('Fazer backup'))) go('patches/backup') };
/* abre com o que esta guardado na pedaleira; ajustes seus que nao foram gravados vao para a versao B */
async function openPatch(label) {
  await flush(); const t = label === 'atual' ? null : linked(label);
  if (t && (S.audition?.tone === t.name || !pstat.on && draftOf(t))) return open1(t.name);      // ja esta na mesa: continua de onde parou
  pend0 = {label, drafts: Object.fromEntries(lib.tones.filter(draftOf).map(t => [t.name, clone(t.plan.blocks)]))};
  try { await post('patch/open', {patch: label}) } catch (e) { pend0 = null; say(e.message, 1) } flow();
}
function opened(r) {
  const t = toneBy(r.tone), old = r.draft && pend0?.drafts[r.tone]; pend0 = null; if (!t) return;
  localStorage['tc.ab.' + r.tone] = JSON.stringify({cur: 'A', A: t.plan.blocks, ...(old ? {B: old} : {})}); if (edTone === r.tone) { ed = null; edTone = null } setTone(r.tone); tab('sala');
  if (PT && r.live) PT.current = r.slot;
  say(old ? tl`${r.slot} como está na pedaleira. Os ajustes que você não tinha salvado estão na versão B.` : r.tweaked ? tl`${r.slot} com os ajustes que você fez na pedaleira e ainda não salvou.` : r.live ? tl`${r.slot} ao vivo: gire e ouça. Só fica na pedaleira quando você salvar.` : tl`${r.slot} aberto pelo backup. Ligue a pedaleira para ouvir.`);
}

/* ---------- abrir ---------- */
function openBox() {
  const q = el('input', {type: 'text', className: 'grow', placeholder: tl('Nome, banco ou música')}), gr = el('div', {className: 'gr2'}), side = el('div', {className: 'cats'}), d = dialog(tl('Abrir um timbre'), 'open', side, gr); let v = PT || pstat.on ? 'patches' : 'mine';
  d.head.insertBefore(q, d.head.lastChild); q.setAttribute('aria-label', tl('Buscar timbre'));
  const fill = () => {
    const f = q.value.trim().toLowerCase(), b = (t, on, fn) => { const x = el('button', {textContent: t, onclick: fn}); if (on != null) x.setAttribute('aria-pressed', on); return x };
    side.replaceChildren(b(tl('Patches da Ampero'), v === 'patches', () => { v = 'patches'; fill() }), b(tl('Favoritos'), v === 'fav', () => { v = 'fav'; fill() }), b(tl('Meus timbres'), v === 'mine', () => { v = 'mine'; fill() }), el('hr'), b(tl('Montar do zero…'), null, () => { d.close(); newBox() }), b(tl('Clonar de um vídeo…'), null, () => { d.close(); tab('clonar') }));
    if (v !== 'mine') { if (!PT) { gr.className = 'gr2'; gr.textContent = tl('Lendo a lista de patches…'); needPatches(); return } gr.className = 'gr2 pgrid'; const l = patchList(f, v === 'fav' ? 'fav' : 'som'); gr.replaceChildren(...l.map(x => patchCell(x, d.close))); if (!l.length) gr.textContent = v === 'fav' && !f ? noFav : tl('Nenhum patch com esse nome.'); return }
    const l = lib.tones.filter(t => !f || toneName(t.name).toLowerCase().includes(f) || plain(t.name).toLowerCase().includes(f)); gr.className = 'gr2 tones';
    gr.replaceChildren(...l.map(t => { const tr = el('button', {className: 'trash', textContent: tl('Tirar da lista'), onclick: async () => { if (!tr.dataset.arm) { tr.dataset.arm = 1; tr.textContent = tl('Tirar mesmo?'); setTimeout(() => { delete tr.dataset.arm; tr.textContent = tl('Tirar da lista') }, 4000); return }
        try { if (t.name === edTone) { await flush(); ed = null; edTone = null } await post('tone/trash', {tone: t.name}); await refresh(); fill(); say(tl('Saiu da lista. O arquivo ficou em tones/.lixeira; o patch na pedaleira não muda.')) } catch (e) { say(e.message, 1) } }});
      return el('div', {className: 'tonerow' + (t.name === edTone ? ' on' : '')}, el('button', {className: 'main', onclick: () => { d.close(); open1(t.name) }}, el('b', {textContent: toneName(t.name)}), el('small', {className: draftOf(t) ? 'hot' : '', textContent: toneFrom(t)}), icons(t.plan.blocks)), tr) }));
    if (!l.length) gr.textContent = f ? tl('Nenhum timbre com esse nome.') : tl('Nada aqui ainda. O que você clonar, montar ou abrir da pedaleira aparece nesta lista.');
  };
  d.fill = () => { if (v !== 'mine') fill() }; d.favs = () => { if (v === 'fav') fill() }; d.onclose = () => openBox.d = null; openBox.d = d; q.oninput = fill; fill(); q.focus();
}

/* ---------- novo ---------- */
function newBox(dest) {
  const name = el('input', {type: 'text', maxLength: 40, placeholder: tl('Ex.: Limpo da igreja')}); name.setAttribute('aria-label', tl('Nome do timbre')); let start = 'limpo';
  const opts = [['limpo', tl('Limpo'), tl('Amp limpo, caixa e reverb'), 'AMP', 'Black Deluxe'], ['crunch', 'Crunch', tl('Marshall antigo, caixa e reverb'), 'AMP', 'Marshell 45'], ['drive', 'Drive', tl('JCM800, caixa, delay e reverb'), 'AMP', 'Marshell 800'], ['vazio', tl('Sala vazia'), tl('Você escolhe tudo'), '', '']];
  const cards = el('div', {className: 'starts', role: 'group'}, ...opts.map(([k, t, s, c, m]) => { const b = el('button', {onclick: () => { start = k; for (const x of cards.children) x.setAttribute('aria-pressed', x === b) }}, ...(c ? [svg(c, model(c, m) || {name: m}, 58)] : [el('span', {className: 'plus', textContent: '+'})]), el('b', {textContent: t}), el('small', {textContent: s})); b.setAttribute('aria-pressed', k === start); return b }));
  const make = el('button', {className: 'pri', textContent: tl('Entrar na Sala')}), err = el('p', {className: 'bad', hidden: true}), d = dialog(dest ? tl`Patch novo no ${dest}` : tl('Montar um timbre do zero'), 'new', el('div', {className: 'in'}, el('label', {}, tl('Nome'), name), el('h3', {textContent: tl('Começar de')}), cards, err, el('div', {className: 'row end'}, make)));
  make.onclick = async () => { make.disabled = true; try { await flush(); const r = await post('tone/new', {name: name.value.trim() || tl('Timbre novo'), start, ...(dest ? {dest} : {})}); await refresh(); d.close(); await open1(r.tone); say(pstat.on ? tl('Clique em "Ouvir na pedaleira" e monte ouvindo.') : tl('Monte à vontade. Para ouvir, ligue a pedaleira.')) } catch (e) { err.textContent = e.message; err.hidden = false; make.disabled = false } };
  name.onkeydown = e => { if (e.key === 'Enter') make.click() }; name.focus();
}
async function tryNam(n, v) {
  try {
    await cat(); await flush(); const r = await post('tone/new', {name: `NAM ${v.name}`.trim()}); await refresh(); setTone(r.tone); tab('sala'); await edload();
    const b = {category: 'NAM', model: `NAM Slot ${n}`, knobs: []}, c = model('NAM', b.model)?.nam; if (c) applyCard(b, c); ed.push(b); if (v.full_rig === false) ed.push({category: 'CAB', model: 'UK Green 4x12', knobs: []}); commit();
    if (pstat.on) listen(); else say(tl('Ligue a pedaleira para ouvir este NAM.'));
  } catch (e) { say(e.message, 1) }
}

/* ---------- gravar na pedaleira ---------- */
/* o que muda no patch original, em palavras, e o que nao muda nas cenas com ajuste proprio */
function delta() {
  const s = planOf()?.source, list = [], stay = []; if (!s || !ed) return {list, stay}; const base = s.blocks, at = n => base.find(a => a.slot === n), is = (a, b) => a && b && a.category === b.category && a.model === b.model, left = base.filter(a => !is(a, ed.find(b => b.slot === a.slot)));
  for (const b of ed) {
    const a = at(b.slot);
    if (!is(a, b)) { const i = left.findIndex(x => is(x, b)); list.push(i >= 0 ? tl`${title(b)} mudou de lugar` : tl`entrou ${title(b)}`); if (i >= 0) left.splice(i, 1); continue }
    for (const p of modelOf(b).params) { const x = a.knobs.find(k => k.index === p.i)?.value ?? p.def, y = val(b, p); if (Math.abs(x - y) < .005) continue; list.push(`${title(b)}, ${p.name}: ${fmt(a, p, x)} → ${fmt(b, p, y)}`); const own = a.own ? a.own[p.i] || [] : a.scenes?.[p.i] ? ownOf(a.scenes[p.i]) : []; if (own.length) stay.push(`${title(b)}, ${p.name} (${sceneN(own)})`) }
    if (!!a.off !== !!b.off) { const own = ownOf(s.powers.map(r => r[a.slot]), a.own_on); list.push(b.off ? tl`${title(b)} desligado` : tl`${title(b)} ligado`); if (own.length) stay.push(tl`${title(b)} ligado ou desligado (${sceneN(own)})`) }
  }
  for (const a of left) list.push(tl`saiu ${title(a)}`);
  return {list, stay};
}
const ascii = s => s.normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^ -~]/g, '').replace(/^[^A-Za-z0-9]+/, '').slice(0, 16).trim();
function saveBox() {
  if (!ed?.length) return; const plan = planOf(), s = plan.source, {list, stay} = delta(), dsp = ed.reduce((a, b) => a + (CAT[b.category]?.dsp ?? .05), 0);
  const name = el('input', {type: 'text', maxLength: 16, value: ascii(s?.name || (plan.strategy === 'novo' ? plan.name : plain(edTone).split(' - ').at(-1)))}); let mode = s ? 'same' : 'free';
  const free = el('select', {}, ...lib.blank.map(x => el('option', {value: x, textContent: x}))), over = el('input', {type: 'text', size: 7, placeholder: 'A12-3', maxLength: 5}), sure = el('input', {type: 'checkbox'}), who = el('span', {className: 'mut'}), err = el('p', {className: 'bad', hidden: true}), ok = el('button', {className: 'pri big'}), note = el('div');
  if (plan.dest && !lib.blank.includes(plan.dest)) free.prepend(el('option', {value: plan.dest, textContent: plan.dest})); free.value = plan.dest || lib.blank.at(-1) || ''; free.setAttribute('aria-label', tl('Slot vazio')); over.setAttribute('aria-label', tl('Patch que será substituído'));
  const radio = (v, t, ...more) => { const r = el('input', {type: 'radio', name: 'where', value: v, checked: v === mode, onchange: () => { mode = v; upd() }}); return el('div', {className: 'where'}, el('label', {}, r, el('b', {textContent: t})), ...more) };
  const hint = t => el('p', {className: 'hint', textContent: t}), sureL = el('label', {className: 'chk'}, sure, who);
  const dest = () => mode === 'same' ? s.patch : mode === 'free' ? free.value : over.value.trim().toUpperCase();
  const upd = () => {
    const x = PT?.patches.find(p => p.label === dest()), full = /^A([1-9]|[1-5]\d|60)-[1-5]$/.test(dest()); sureL.hidden = mode !== 'over' || !full; who.textContent = tl` Apagar o que está no ${dest()}${x ? ` (${x.blank ? tl('vazio') : x.name || x.backup_name})` : ''}`; free.disabled = mode !== 'free'; over.disabled = mode !== 'over';
    ok.textContent = mode === 'same' ? tl`Atualizar o ${s.patch}` : full ? tl`Salvar no ${dest()}` : tl('Salvar'); ok.disabled = !!S.job || !pstat.on || !full || !ascii(name.value) || mode === 'over' && !sure.checked;
    note.replaceChildren(...(pstat.on ? [] : [el('p', {className: 'bad', textContent: tl('A pedaleira está desligada ou sem o cabo USB. Ligue para salvar; seus ajustes já estão guardados no computador.')})]),
      ...(stay.length ? [el('p', {className: 'care', textContent: tl`Estas cenas têm ajuste próprio e continuam com o som de antes: ${stay.join('; ')}. Para mudar nelas, use a própria pedaleira.`})] : []), ...(dsp > 1 ? [el('p', {className: 'care', textContent: tl`O DSP estimado passa de 100% (${Math.round(dsp * 100)}%): a pedaleira pode recusar algum bloco. A conferência avisa se isso acontecer.`})] : []));
  };
  const body = el('div', {className: 'in'}, el('label', {}, tl('Nome do patch (até 16, sem acento)'), name), el('div', {className: 'wheres', role: 'radiogroup'},
    ...(s ? [radio('same', tl`Atualizar o ${s.patch} (${s.name || tl('sem nome')})`, hint(list.length ? tl('Muda só isto; cenas, footswitches e o resto do patch continuam iguais:') : tl('Nada mudou no som; salva só o nome.')), ...(list.length ? [el('ul', {}, ...list.slice(0, 7).map(t => el('li', {textContent: t})), ...(list.length > 7 ? [el('li', {textContent: tl`e mais ${list.length - 7}`})] : []))] : []))] : []),
    radio('free', s ? tl('Salvar uma cópia num slot vazio') : tl('Num slot vazio'), el('div', {className: 'row'}, free, ...(s ? [hint(tl`O ${s.patch} fica como está.`)] : []))), radio('over', tl('Por cima de outro patch'), el('div', {className: 'row'}, over, sureL))),
    note, err, el('div', {className: 'row end'}, hint(tl('O que estava no slot vai para backups/ antes, e o ToneCraft confere tudo depois.')), ok));
  const d = dialog(tl('Salvar na pedaleira'), 'save', body); saving = {d, body, err, ok, upd}; d.onclose = () => saving = null;
  for (const x of [name, over]) x.oninput = upd; free.onchange = sure.onchange = upd; upd(); name.focus(); name.select();
  ok.onclick = async () => { err.hidden = true; ok.disabled = true; ok.textContent = tl('Salvando e conferindo…'); d.locked = true;
    try { await flush(); await post('tone/save', payload()); await post('tone/apply', {tone: edTone, dest: dest(), name: ascii(name.value), write: true, update: mode === 'same', overwrite: mode === 'over' && sure.checked}) } catch (e) { jobfail(e.message) } };
}
/* erro de uma tarefa: se o dialogo de gravar esta aberto, a explicacao aparece nele */
function jobfail(m) {
  pend0 = null; if (playFail(m)) return true; flow(); if (!saving) return false; const full = /(A\d+-\d) tem conteudo/.exec(m); saving.d.locked = false; saving.err.hidden = false;
  saving.err.textContent = full ? tl`O ${full[1]} não está vazio. Escolha outro slot, ou "Por cima de outro patch" se quiser apagar o que está lá.` : ts(m).replace(/^erro: /, ''); if (!S.audition) saving.err.textContent += tl(' Seus ajustes estão guardados; "Ouvir na pedaleira" volta ao vivo.'); saving.upd(); say(''); return true;
}
function applied(r) {
  if (edTone === r.tone) { record(); draw() } const line = tl`Salvo e conferido no ${r.dest}.`; if (PT) { const x = PT.patches.find(p => p.label === r.dest); if (x) Object.assign(x, {name: r.name, blank: false, chain: planOf()?.blocks.map(b => ({category: b.category, model: b.model})) || x.chain}) }
  if (!saving) return say(line); const d = saving.d; d.locked = false; say('');
  const next = (t, f, pri) => el('button', {className: pri ? 'pri' : '', textContent: t, onclick: () => { d.close(); f() }});
  saving.body.replaceChildren(el('p', {className: 'done', textContent: line}), el('p', {className: 'hint', textContent: tl`${r.name} já está na pedaleira.` + (r.scenes?.length ? tl` Com ajuste próprio, ficou como estava: ${r.scenes.map(ts).join('; ')}.` : '')}),
    el('div', {className: 'row'}, next(tl('Continuar na Sala'), () => {}, 1), next(tl('Abrir outro timbre'), () => openBox()), next(tl('Gravar um vídeo tocando'), () => { const t = trackOf(toneBy(r.tone) || {}); if (t) $('track').value = t; tab('gravar') })));
  saving.body.querySelector('button').focus();
}

/* ---------- para onde vai o resultado de cada tarefa ---------- */
function landed(o) {
  if (o.track) { if (songFor === 'rec' && songDlg) { useSong(o.track); say(tl('Backing pronto.')) } else if (here === 'clonar') { useSong(o.track); say(tl('Música baixada. Agora escolha o trecho.')) } else say(tl`${plain(o.track)} foi baixada. Está em Clonar de um vídeo.`); return true }
  if (o.opened) { opened(o.opened); return true }
  if (o.applied) { applied(o.applied); return true }
  if (o.played) { if (playing?.tone === o.played) { say(''); playing.done('toque') } else say(tl('Gravado.')); return true }
  if (o.gatecal) { say(tl('Gate calibrado. Agora ele pode entrar em qualquer timbre.')); return true }
  if (o.tone) {
    const t = toneBy(o.tone); if (!t) return false;
    if (o.cloned && (edTone !== o.tone || !ed)) try { localStorage['tc.fin'] = o.tone } catch {}        // o acabamento abre sozinho na primeira vez que o clone aparece
    if (edTone === o.tone && ed) { other(t.plan.blocks, tl('Resultado pronto')); if (here === 'clonar') tab('sala'); if (o.cloned) finPanel(true); else songPanel(true) }
    else { delete localStorage['tc.ab.' + o.tone]; if (here === 'clonar') { ed = null; edTone = null; setTone(o.tone); tab('sala'); say(pstat.on ? tl('Timbre montado. Clique em "Ouvir na pedaleira" e ajuste.') : tl('Timbre montado. Ligue a pedaleira para ouvir.')) } else say(tl`${toneName(o.tone)} está pronto em "Meus timbres".`) }
    return true;
  }
  return false;
}
es.addEventListener('message', () => { const o = S.job_result?.out; if (!READY || S.job || !o?.patches || PT === o.patches || flow.jid === S.jid) return; flow.jid = S.jid; PT = o.patches; cat().then(flow) });
/* redesenha a tela em que voce esta (dados novos, pedaleira ligada ou desligada) */
function flow() {
  if (!READY) return; lcd(); if (here === 'inicio') home(); else if (here === 'clonar') cloneDraw(); else if (here === 'patches') { patchesDraw(); needPatches() }
  else if (here === 'gravar') { const t = S.audition && toneBy(S.audition.tone); $('gtone').textContent = t ? toneName(t.name) + (t.plan.source && !draftOf(t) ? '' : tl(' (ao vivo, com ajustes ainda não salvos no patch)')) : tl('o patch que estiver na pedaleira'); $('gopen').hidden = !pstat.on && !TONE } else if (here === 'sala') edload();
  if (songDlg) tracksDraw(); openBox.d?.fill(); saving?.d.locked || saving?.upd();
}
function enter(n, from) { if (n === 'patches') tried = null; if (n === 'sala' && from && from !== 'sala') back = from; if (n !== 'sala') $('refau').pause(); flow() }
let busy = null; es.addEventListener('message', () => { if (READY && busy !== !!S.job) { busy = !!S.job; if (here !== 'sala') flow(); else { bar(); saving?.d.locked || saving?.upd() } } });
cat().then(() => flow()).catch(() => {});
