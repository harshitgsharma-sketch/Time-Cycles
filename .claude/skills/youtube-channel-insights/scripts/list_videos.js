// Run in the built-in browser on https://www.youtube.com/@<handle>/videos (javascript_tool).
// Step 1: scroll the grid until every video is loaded, then fetch each watch page for its publish date.
// It can exceed the 45 s tool limit on big channels: the work continues in the page, so poll window.__V afterwards
// (e.g. `await new Promise(r=>setTimeout(r,20000)); window.__V?.length`).
for (let i = 0; i < 25; i++) { window.scrollTo(0, document.documentElement.scrollHeight); await new Promise(r => setTimeout(r, 1200)); }
const it = [...document.querySelectorAll('ytd-rich-item-renderer')].map(e => {
  const a = e.querySelector('a#video-title-link, a#video-title, h3 a');
  return { id: (a?.href || '').match(/v=([\w-]+)/)?.[1], t: a?.textContent.trim(), m: /Members only/i.test(e.innerText) };
});
const out = []; let k = 0;
async function worker() {
  while (k < it.length) {
    const v = it[k++];
    try {
      const h = await (await fetch('/watch?v=' + v.id)).text();
      const d = (h.match(/"publishDate":"([^"]+)"/) || [])[1];
      out.push({ ...v, d });
    } catch (e) { out.push({ ...v, err: String(e) }); }
  }
}
await Promise.all([1, 2, 3, 4, 5, 6].map(worker));
window.__V = out;
// Step 2 (separate call): print one line per video, oldest first. M = members-only (transcript not readable).
// window.__V.slice().sort((a,b)=>(a.d||'').localeCompare(b.d||'')).map(v=>(v.d||'?').slice(0,10)+'|'+(v.m?'M':'P')+'|'+v.id+'|'+v.t).join('\n')
out.length + ' videos, ' + out.filter(x => x.m).length + ' members-only';
