// how-to video 14 (Mike 2026-12-01): Gem Miner's Midweek meeting (Gem Miner Beta 6 + GemStash Beta 115).
// No jw.org pictures or videos: Gem Miner shows titles only; GemStash gets pretend cards (Mike's banners).
const {phone, sleep} = require('./howto-lib.js'); const fs = require('fs');
const SP = process.argv[2], GM = 'http://127.0.0.1:8765/gemminer/';
(async () => {
  fs.rmSync(SP + '/p14', {recursive: true, force: true});
  const P = await phone({port: 9374, prof: SP + '/p14'});
  const {ev, cap, tap, smooth, send} = P;
  await ev(`document.getElementById('gsSplash') && document.getElementById('gsSplash').remove(); db.limitMin = 0; db.auto = false; save(); 1`);
  console.log(await P.pretend()); await sleep(1500);
  // Gem Miner reads jw.org's lists once (kept 7 days), so it's ready when we record
  await send('Page.navigate', {url: GM}); await sleep(3000);
  for (let n = 0; n < 120; n++){ await sleep(2000); if (await ev(`typeof INDEX !== 'undefined' && !!INDEX && !loading && MEETINGS.length > 0`)) break; }
  console.log('index', await ev(`INDEX ? INDEX.length : 0`), 'weeks', await ev(`MEETINGS.length`));
  await send('Page.navigate', {url: GM}); await sleep(1500);
  for (let n = 0; n < 20; n++){ await sleep(500); if (await ev(`MEETINGS.length > 0 && !!document.querySelector('[data-mtg]')`)) break; }
  await P.start();
  cap('Gem Miner can get you ready for the midweek meeting'); await sleep(2600);
  await tap(`document.getElementById('gmSplash')`); await sleep(900);
  cap('Under Midweek meeting: this week and next week'); await smooth(`document.querySelector('.mtgs').scrollIntoView({behavior: 'smooth', block: 'center'})`, 1200);
  await sleep(2000);
  cap('Tap a week'); await tap(`document.querySelector('[data-mtg]')`, `(async () => { await openMeeting(meetingWeek(0)); return 1; })()`); await sleep(2400);
  cap('First, everything from the meeting itself: the workbook’s videos…'); await sleep(2600);
  const firstRef = `[...document.querySelectorAll('.item')].find(e => /from the workbook/.test(e.innerText))`;
  cap('…and the publications it refers to, read by jw.org’s narrators');
  await smooth(`const e = ${firstRef}; e && window.scrollTo({top: e.getBoundingClientRect().top + scrollY - 260, behavior: 'smooth'})`, 1800);
  await smooth(`window.scrollBy({top: 380, behavior: 'smooth'})`, 2200);
  cap('Then more gems on the meeting’s themes, verses and songs');
  await smooth(`window.scrollBy({top: 520, behavior: 'smooth'})`, 2600);
  cap('Tap ✓ to leave out anything you don’t want'); await sleep(600);
  await tap(`[...document.querySelectorAll('.item')].filter(e => !/from the workbook/.test(e.innerText)).map(e => e.querySelector('.tog.in')).filter(Boolean).slice(-1)[0]`); await sleep(2000);
  cap('The week’s workbook page on wol.jw.org is one tap away');
  await smooth(`window.scrollTo({top: 0, behavior: 'smooth'})`, 1400);
  await tap(`document.querySelector('.mnote a')`, `1`); await sleep(2200);
  cap('Then send it to GemStash'); await tap(`document.getElementById('sendBtn')`); await sleep(2600);
  await tap(`document.querySelector('.sheet a.main')`, `1`); await sleep(300);
  const link = await ev(`document.querySelector('.sheet a.main').href`);
  await send('Page.navigate', {url: link});
  cap('GemStash opens and asks to start the focus');
  for (let n = 0; n < 20; n++){ await sleep(500); if (await ev(`!!document.getElementById('focusGo')`)) break; }
  await ev(`window.toast = () => {}; db.limitMin = 0; db.auto = false; save(); 1`); await sleep(2200);
  await tap(`document.getElementById('focusGo')`);
  cap('The opening screen names the week’s Bible reading');
  for (let n = 0; n < 30; n++){ await sleep(500); if (await ev(`db.ideas.some(i => i.lkind === 'mtg' && i.pulledOn === today())`)) break; }
  console.log(await P.pretend()); await sleep(2800);
  await ev(`document.getElementById('focusSplash') && document.getElementById('focusSplash').click(); 1`); await sleep(400);
  await ev(`document.getElementById('focusSplash') && document.getElementById('focusSplash').remove(); feedTop && feedTop(); 1`); await sleep(500);
  const F = `document.getElementById('feed')`;
  const slideOf = test => `[...${F}.children].findIndex(s => { const c = s.querySelector('.card[data-id]'); const i = c && findIdea(c.dataset.id); return !!i && (${test}); })`;
  const go = k => `const k = ${k}; k >= 0 && ${F}.scrollTo({top: ${F}.children[k].offsetTop, behavior: 'smooth'})`;
  console.log(await ev(`[...${F}.children].slice(0, 8).map(s => { const c = s.querySelector('.card[data-id]'); const i = c && findIdea(c.dataset.id); return s.dataset.n ? 'video:' + ((db.watch.daily.items[s.dataset.n] || {}).title || '').slice(0, 25) : i ? (i.lkind || i.topic) + ':' + (i.title || '').slice(0, 20) : s.className; }).join(' | ')`));
  cap('Today brings the meeting’s gems'); await sleep(2200);
  cap('The theme Bible chapter is the week’s Bible reading'); await smooth(go(slideOf(`i.lkind === 'nwt'`)), 2800);
  cap('Each reference is a 🎧 card: “From the meeting workbook”'); await smooth(go(slideOf(`i.lkind === 'mtg'`)), 2600);
  cap('Tap ▶ to listen'); await tap(`[...document.querySelectorAll('.lcard')].find(c => /meeting workbook/.test(c.innerText)).querySelector('.lplay')`); await sleep(3200);
  await ev(`stopListening && stopListening(); 1`);
  cap('A workbook video not on jw.org yet comes in once it’s out: just open the week again'); await sleep(3600);
  console.log(await P.audit());
  await P.stop('14-meeting', {title: 'Midweek meeting', sub: 'Gem Miner gathers the week’s meeting', note: 'Sample cards stand in for jw.org content'});
  console.log('errors', P.errs.slice(0, 5)); P.close(); process.exit(0);
})().catch(e => { console.error(e); process.exit(1); });
