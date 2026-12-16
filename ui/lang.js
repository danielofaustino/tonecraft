/* ToneCraft · idioma. O texto em portugues fica no codigo e e a chave; ui/en.js tem o ingles. Sem entrada, aparece o portugues.
   tl('texto')  tl`O ${slot} não está vazio`  -> texto da tela; o que entra em ${} nunca e traduzido (nome de patch, musica, timbre)
   ts(msg)      -> mensagem que veio do servidor (tarefa, erro, motivo), so na hora de mostrar: a logica compara o texto original
   O servidor entrega a pagina com <html lang="en"> ou "pt-BR"; trocar o idioma recarrega a tela (Configuracoes). */
const EN_ON = document.documentElement.lang === 'en', LOCALE = EN_ON ? 'en-US' : 'pt-BR';
const langOf = (map, k) => Object.hasOwn(map, k) ? map[k] : null;
function tl(s, ...v) {
  if (typeof s === 'string') return EN_ON && langOf(EN.screen, s) || s;
  const k = s.reduce((a, x, i) => a + `{${i - 1}}` + x);
  return (EN_ON && langOf(EN.screen, k) || k).replace(/\{(\d+)\}/g, (_, i) => v[i]);
}
/* "{0}" e um valor (nao atravessa "; ", que separa motivos); "{0*}" e um valor que tambem e mensagem do app, traduzido por sua vez */
const LANG_RULES = !EN_ON ? [] : Object.entries(EN.server).filter(([k]) => k.includes('{')).map(([k, en]) => {
  const at = [], re = k.split(/(\{\d\*?\})/).map(x => { const m = /^\{(\d)(\*?)\}$/.exec(x); if (!m) return x.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); at.push([m[1], !!m[2]]); return m[2] ? '([^]+?)' : '((?:(?!; )[^])+?)' });
  return {re: RegExp(`^${re.join('')}$`), at, en, size: k.replace(/\{\d\*?\}/g, '').length};
}).sort((a, b) => b.size - a.size);      // dois modelos servem: vale o mais especifico
function tsOne(m) {
  const en = langOf(EN.server, m); if (en) return en;
  for (const r of LANG_RULES) { const x = r.re.exec(m); if (x) return r.en.replace(/\{(\d)\}/g, (_, n) => { const i = r.at.findIndex(a => a[0] === n); return r.at[i][1] ? ts(x[i + 1]) : x[i + 1] }) }
  return null;
}
function ts(msg) {
  if (!EN_ON || typeof msg !== 'string' || !msg) return msg;
  if (msg.includes('\n')) return msg.split('\n').map(ts).join('\n');
  const m = msg.replace(/^erro: /, ''), one = tsOne(m); if (one) return one;
  for (const cut of ['; ', '. ']) for (let i = m.lastIndexOf(cut); i > 0; i = m.lastIndexOf(cut, i - 1)) {      // motivos e frases somados numa linha so
    const a = cut === '. ' ? m.slice(0, i + 1) : m.slice(0, i), left = tsOne(a); if (left) return left + (cut === '. ' ? ' ' : cut) + ts(m.slice(i + 2));
  }
  return m;
}
/* dia sem ambiguidade: 16/12 em portugues, Dec 16 em ingles (12/16 e 16/12 se confundem) */
const langDay = (d, m, y) => EN_ON ? new Date(2000, m - 1, d).toLocaleDateString('en-US', {day: 'numeric', month: 'short'}) + (y ? ', ' + y : '') : `${String(d).padStart(2, '0')}/${String(m).padStart(2, '0')}${y ? '/' + y : ''}`;
/* campos de numero: virgula ou ponto, nos dois idiomas (o type=number do navegador so aceita um deles) */
const langNum = t => parseFloat(String(t).replace(',', '.')), langShow = v => String(v ?? '').replace('.', EN_ON ? '.' : ',');
function langField(e, lo, hi) {
  e.addEventListener('input', () => { const v = e.value.replace(/[^\d.,]/g, ''); if (v !== e.value) e.value = v });
  e.addEventListener('keydown', k => { const d = {ArrowUp: 1, ArrowDown: -1}[k.key]; if (!d) return; k.preventDefault(); e.value = langShow(+Math.max(lo, Math.min(hi, (langNum(e.value) || lo - d) + d)).toFixed(1)); e.dispatchEvent(new Event('input')); e.dispatchEvent(new Event('change')) });
}
/* textos fixos da pagina, uma vez, antes de a tela aparecer */
function langPage(root = document) {
  if (!EN_ON) return;
  for (const e of root.querySelectorAll('[data-tl]')) e.textContent = tl(e.dataset.tl);      // mesma palavra, outro sentido (Início do menu, Início do trecho): data-tl diz a entrada
  const w = document.createTreeWalker(root.body || root, NodeFilter.SHOW_TEXT, n => /^(SCRIPT|STYLE)$/.test(n.parentNode.nodeName) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT);
  while (w.nextNode()) { const n = w.currentNode, t = n.data.trim(), en = t && langOf(EN.screen, t); if (en) n.data = n.data.replace(t, () => en) }
  for (const a of ['title', 'placeholder', 'aria-label', 'alt']) for (const e of root.querySelectorAll(`[${a}]`)) { const en = langOf(EN.screen, e.getAttribute(a)); if (en) e.setAttribute(a, en) }
}
