// Run in the built-in browser right after navigating to https://www.youtube.com/watch?v=<id> (javascript_tool).
// Opens the page's own "Show transcript" panel (YouTube serves auto-translated English for many Hindi videos)
// and returns a compact extract instead of the whole transcript, to save context.
// MODE: 'method' keeps passages about cycles/timing; 'calls' keeps passages with index levels + direction words,
// plus the closing lines, where creators usually state their view. 'full' returns everything (long videos are big).
const MODE = 'method';
const CAP = 9000;
const sleep = ms => new Promise(r => setTimeout(r, ms)); await sleep(3000);
if (document.body.innerText.includes('Members-only content')) { 'MEMBERS ONLY' } else {
  document.querySelector('#description-inline-expander #expand, tp-yt-paper-button#expand')?.click(); await sleep(700);
  [...document.querySelectorAll('button')].find(b => /Show transcript/i.test(b.innerText))?.click();
  let segs = []; for (let i = 0; i < 15; i++) { await sleep(1000); segs = [...document.querySelectorAll('ytd-transcript-segment-renderer, transcript-segment-view-model')]; if (segs.length) break; }
  const T = segs.map(s => s.innerText.replace(/\s+/g, ' ').trim().replace(/^(\d+:\d+(:\d+)?)\s+[\d a-z,]+?(seconds?|minutes?|hours?)\s/, '[$1] '));
  let body;
  if (!T.length) body = 'NO TRANSCRIPT';
  else if (MODE === 'full') body = T.join(' ');
  else if (MODE === 'method') {
    const kw = /cycle|gann|saros|eclipse|degree|anniversar|square|solstice|equinox|moon|samvat|repeat|pattern|\b\d+ ?(years?|days?|weeks?|months?)\b|calendar|season|generation|indicator|signal|ratio|average|valuation|flow|breadth/i;
    const keep = new Set(); T.forEach((t, i) => { if (kw.test(t)) { keep.add(i - 1); keep.add(i); keep.add(i + 1); } });
    body = [...keep].filter(i => i >= 0 && i < T.length).sort((a, b) => a - b).map(i => T[i]).join(' ');
  } else {
    const lvl = /\b\d{1,2}[,.]?\d{3}\b|4.digit/i;
    const dir = /bull|bear|short|crash|buy|sell|top|bottom|target|correction|fall|rally|all.time|ATH|upside|downside|go(ing)? (up|down)|higher|lower/i;
    const sc = T.filter(t => lvl.test(t) && dir.test(t)).slice(0, 8).join(' ');
    body = sc.slice(0, 900) + ' ... END: ' + T.slice(-7).join(' ').slice(0, 700);
  }
  // A transcript in Devanagari script with English words spelled out phonetically is garbled auto-captioning: skip it.
  document.title.slice(0, 60) + ' | segs=' + T.length + '\n' + body.slice(0, CAP);
}
