/* Molas: o movimento parte do que esta na tela, guarda a velocidade e muda de alvo a qualquer instante, sem travar a entrada.
   damping 1 = assenta sem passar do ponto (padrao); ~0.8 so quando a mao soltou com impulso. response = segundos ate chegar.
   Principios: apple-design de gethamster/skills (MIT). Codigo proprio. */
const calm = matchMedia('(prefers-reduced-motion: reduce)'), REST = {x: 0, y: 0, s: 1, o: 1}, springs = new WeakMap(), moving = new Set();
let frame = 0, onframe = null;
const rubber = (over, size, c = .55) => over * size * c / (size + c * Math.abs(over));       // resiste cada vez mais depois do limite
const project = (v, rate = .99) => v / 1000 * rate / (1 - rate);                             // onde o gesto ia parar
const stateOf = e => springs.get(e) || (springs.set(e, {cur: {...REST}, vel: {x: 0, y: 0, s: 0, o: 0}, to: {...REST}}), springs.get(e));
function paintSpring(e, m) {
  const {x, y, s, o} = m.cur, still = !x && !y && s === 1; e.style.transform = still ? '' : `translate(${x.toFixed(2)}px,${y.toFixed(2)}px) scale(${s.toFixed(4)})`; e.style.opacity = o === 1 ? '' : clamp01(o);
}
const clamp01 = v => Math.max(0, Math.min(1, v));
/* poe direto no lugar (arrasto 1:1), sem mola */
function put(e, at) { const m = stateOf(e); moving.delete(e); m.done = null; Object.assign(m.cur, at); Object.assign(m.to, m.cur); for (const k in m.vel) m.vel[k] = 0; paintSpring(e, m) }
function spring(e, to, {damping = 1, response = .35, from, velocity, done} = {}) {
  const m = stateOf(e); if (from) Object.assign(m.cur, from); if (velocity) Object.assign(m.vel, velocity); Object.assign(m.to, to); m.done = done || null;
  if (calm.matches) {       // sem deslize nem escala: so uma passagem de opacidade
    const a = m.cur.o; Object.assign(m.cur, m.to); for (const k in m.vel) m.vel[k] = 0; moving.delete(e); paintSpring(e, m);
    if (a !== m.to.o) e.animate([{opacity: a}, {opacity: m.to.o}], {duration: 150}); if (done) setTimeout(() => m.done === done && done(), a !== m.to.o ? 150 : 0); return;
  }
  m.k = (2 * Math.PI / response) ** 2; m.c = 4 * Math.PI * damping / response; moving.add(e); e.style.willChange = 'transform,opacity'; paintSpring(e, m); if (!frame) { frame = requestAnimationFrame(tick); tick.t = 0 }
}
function tick(t) {
  const dt = Math.min(.12, tick.t ? (t - tick.t) / 1000 : .016), n = Math.ceil(dt / .004), h = dt / n; tick.t = t; const ends = [];
  for (const e of moving) {
    const m = springs.get(e); if (!e.isConnected) { moving.delete(e); continue }
    for (let i = 0; i < n; i++) for (const k in m.cur) { m.vel[k] += (m.k * (m.to[k] - m.cur[k]) - m.c * m.vel[k]) * h; m.cur[k] += m.vel[k] * h }
    const near = (k, d, v) => Math.abs(m.to[k] - m.cur[k]) < d && Math.abs(m.vel[k]) < v;
    if (near('x', .3, 8) && near('y', .3, 8) && near('s', .001, .03) && near('o', .01, .2)) { Object.assign(m.cur, m.to); for (const k in m.vel) m.vel[k] = 0; moving.delete(e); e.style.willChange = ''; if (m.done) ends.push(m) }
    paintSpring(e, m);
  }
  onframe?.(); frame = moving.size ? requestAnimationFrame(tick) : 0; for (const m of ends) { const f = m.done; m.done = null; f?.() }
}
/* o elemento ja esta no lugar novo: faz ele vir de onde estava (retangulo medido antes) */
function flyFrom(e, r, opt) {
  const b = e.getBoundingClientRect(); if (!b.width || !r.width) return;
  spring(e, {x: 0, y: 0, s: 1, o: 1}, {...opt, from: {x: r.left + r.width / 2 - b.left - b.width / 2, y: r.top + r.height / 2 - b.top - b.height / 2, s: r.width / b.width, o: 1}});
}
/* velocidade da mao nos ultimos instantes, em px/s */
function trail() {
  const p = []; return {add(ev) { p.push([ev.timeStamp, ev.clientX, ev.clientY]); while (p.length > 2 && ev.timeStamp - p[0][0] > 90) p.shift() },
    v(now) { const a = p[0], b = p.at(-1), d = b && b[0] - a[0]; return !d || now - b[0] > 100 ? {x: 0, y: 0} : {x: (b[1] - a[1]) / d * 1000, y: (b[2] - a[2]) / d * 1000} }};
}
