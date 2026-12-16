// Demos play like GIFs: only while on screen, and never by themselves for people who ask for less motion.
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
const pt = document.documentElement.lang.startsWith('pt');
const icon = { play: '<path d="M8 5v14l11-7z"/>', pause: '<path d="M7 5h4v14H7zM13 5h4v14h-4z"/>' };

for (const v of document.querySelectorAll('video')) {
  const b = document.createElement('button');
  let wanted = !calm;
  const paint = () => {
    b.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true">${v.paused ? icon.play : icon.pause}</svg>`;
    b.setAttribute('aria-label', v.paused ? (pt ? 'Tocar a demonstração' : 'Play the demo') : (pt ? 'Pausar a demonstração' : 'Pause the demo'));
  };
  b.type = 'button'; b.className = 'toggle'; v.controls = false; v.after(b); paint();
  v.addEventListener('play', paint); v.addEventListener('pause', paint);
  b.onclick = () => { wanted = v.paused; if (wanted) v.play().catch(() => {}); else v.pause(); };
  new IntersectionObserver(([e]) => { if (!e.isIntersecting) v.pause(); else if (wanted) v.play().catch(() => {}); }, { threshold: .35 }).observe(v);
}

for (const b of document.querySelectorAll('.copy')) {
  b.hidden = !navigator.clipboard;
  b.onclick = async () => {
    const was = b.textContent;
    try { await navigator.clipboard.writeText(b.previousElementSibling.textContent.trim()); b.textContent = pt ? 'Copiado' : 'Copied'; }
    catch { b.textContent = pt ? 'Selecione e copie o texto' : 'Select and copy the text'; }
    setTimeout(() => { b.textContent = was; }, 1800);
  };
}

const menu = document.querySelector('.support');
document.addEventListener('click', e => { if (menu.open && !menu.contains(e.target)) menu.open = false; });
document.addEventListener('keydown', e => { if (e.key === 'Escape' && menu.open) { menu.open = false; menu.querySelector('summary').focus(); } });
