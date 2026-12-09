// Makes a daily Instagram Story (1 product, 9:16) or a weekly carousel (5 products) and queues it through the store. No cost: uses the same free GitHub runner.
import fs from 'node:fs'; import path from 'node:path'; import { execFileSync } from 'node:child_process';
import { isCloth } from '../lib/cloth.mjs';
import { facts, keywordHashtags, CTA, ctaLines } from '../lib/caption.mjs';
const HERE = path.dirname(new URL(import.meta.url).pathname), ROOT = path.resolve(HERE, '../..');
const SITE = (process.env.SITE || 'https://alvaxpress.store').replace(/\/$/, ''), PW = process.env.ADMIN_PASSWORD || '', MODE = process.env.MODE === 'carousel' ? 'carousel' : 'story';
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const adm = async (b) => { const go = () => fetch(SITE + '/api/admin', { method: 'POST', headers: { 'content-type': 'application/json', 'x-admin-password': PW, 'x-job': 'github' }, body: JSON.stringify(b) }); const r = await go().catch(() => sleep(1500).then(go)); const j = await r.json().catch(() => ({})); if (r.status === 423) { console.log('Emergency lock is ON - stopping.'); process.exit(0); } if (!r.ok) throw new Error((j.error || r.status) + ''); return j; };
if (!PW) { console.error('ADMIN_PASSWORD secret is missing in GitHub.'); process.exit(1); }
const isMine = (x) => (MODE === 'story' ? /^Story:/ : /^Carousel:/).test(x.name || '');
const q0 = (await adm({ action: 'socialGet' })).q || [];
if (process.env.EVENT === 'schedule' && q0.some((x) => isMine(x) && x.st !== 'failed' && x.st !== 'missed' && Date.now() - (x.done || x.at || 0) < (MODE === 'story' ? 5 : 72) * 36e5)) { console.log('Already posted recently - nothing to do.'); process.exit(0); }
const dl = async (u) => { const r = await fetch(u.startsWith('/') ? SITE + u : u); if (!r.ok) throw new Error('HTTP ' + r.status); const ct = r.headers.get('content-type') || 'image/jpeg'; if (!/^image\//.test(ct)) throw new Error('not an image'); return 'data:' + ct + ';base64,' + Buffer.from(await r.arrayBuffer()).toString('base64'); };
const prods = await (await fetch(SITE + '/api/products')).json(); const list = Array.isArray(prods) ? prods : prods.items || [];
const recent = new Set(q0.filter((x) => x.pid).slice(-30).flatMap((x) => String(x.pid).split(',')));
const EXT = /^https:\/\/(cdn\.shescale\.in|she-scale\.s3\.ap-south-1\.amazonaws\.com|dashboard\.getprintx\.com)\//; const usable = (u) => typeof u === 'string' && (u.startsWith('/') || EXT.test(u));
const catsOf = (p) => p.cats || p.categories || [];
let pool = list.filter((p) => isCloth(p) && !p.isDig && !p.draft && p.images && usable(p.images[0]) && !(p.stock !== null && p.stock !== undefined && p.stock <= 0) && !catsOf(p).includes('digital'));
const fresh = pool.filter((p) => !recent.has(p.id)); if (fresh.length >= (MODE === 'story' ? 1 : 5)) pool = fresh;
for (let i = pool.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [pool[i], pool[j]] = [pool[j], pool[i]]; }
const want = MODE === 'story' ? 1 : 5, picks = [];
for (const p of pool) { if (picks.length >= want) break; try { picks.push({ p, src: await dl(p.images[0]), name: String(p.name).split(/[|–—]/)[0].replace(/\s+/g, ' ').trim().slice(0, 44) }); } catch (e) { console.log('skipped', e.message); } }
if (picks.length < want) throw new Error('not enough products with usable pictures');
fs.mkdirSync(path.join(HERE, 'work'), { recursive: true });
for (const [i, pk] of picks.entries()) { try { const f = path.join(HERE, 'work', 'src' + i + '.img'); fs.writeFileSync(f, Buffer.from(pk.src.split(',')[1], 'base64')); const [w, h] = execFileSync('ffprobe', ['-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0:s=x', f]).toString().trim().split('x').map(Number); pk.w = w; pk.h = h; } catch { pk.w = pk.h = 0; } }
// shows the photo as large as the card allows, but never stretched more than 2.2x its real size (so small photos stay sharp), and never cropped
const fit = (pk, bw, bh) => { if (!pk.w) return `style="width:100%;height:100%"`; const k = Math.min(bw / pk.w, bh / pk.h, 2.2); return `style="width:${Math.round(pk.w * k)}px;height:${Math.round(pk.h * k)}px"`; };
let cb = null; try { cb = await (await fetch(SITE + '/api/cashback')).json(); } catch {}
const cbLine = cb && cb.on ? (cb.type === 'fixed' ? `Rs ${cb.value} CASHBACK` : `${cb.value}% CASHBACK`) : '';
const fontDir = path.join(ROOT, '.github/voicereel/assets/fonts');
const font = (n, f) => fs.existsSync(path.join(fontDir, f)) ? `@font-face{font-family:'${n}';src:url('file://${path.join(fontDir, f)}');font-weight:100 900}` : '';
const CSS = `${font('Bodoni Moda', 'BodoniModa.ttf')}${font('Montserrat', 'Montserrat.ttf')}${font('Dancing Script', 'DancingScript.ttf')}
*{box-sizing:border-box;margin:0}html,body{width:var(--w);height:var(--h)}body{position:relative;overflow:hidden;font-family:'Montserrat',Arial,sans-serif;color:#3b2330;background:linear-gradient(170deg,#ffffff 0%,#fff8f5 50%,#fff0e4 100%)}
.bk{position:absolute;inset:0;background:radial-gradient(circle at 85% 8%,rgba(212,160,23,.12),transparent 40%),radial-gradient(circle at 8% 92%,rgba(214,69,111,.07),transparent 45%)}
.brand{position:absolute;left:0;right:0;text-align:center;font-weight:800;letter-spacing:14px;color:#7a2447;font-size:48px}
.card{position:absolute;background:#fff;border-radius:44px;box-shadow:0 24px 60px rgba(90,40,50,.14);display:flex;align-items:center;justify-content:center;padding:24px}.card img{object-fit:contain;flex:none;filter:brightness(1.05) contrast(1.04) saturate(1.05)}
.big{font-family:'Montserrat',Arial,sans-serif;font-weight:900;letter-spacing:-1px;background:linear-gradient(90deg,#8e2a52,#d6456f 50%,#e08a4a);-webkit-background-clip:text;color:transparent;text-align:center;position:absolute;left:0;right:0;line-height:1.05}
.script{font-family:'Dancing Script',cursive;font-weight:700;color:#3b2330;text-align:center;position:absolute;left:0;right:0}
.pill{position:absolute;left:50%;transform:translateX(-50%);white-space:nowrap;background:linear-gradient(90deg,#d6456f,#e08a4a);color:#fff;font-weight:800;letter-spacing:3px;border-radius:70px;text-shadow:0 2px 6px rgba(90,20,50,.35);box-shadow:0 14px 34px rgba(214,69,111,.4)}
.badge{position:absolute;width:210px;height:210px;border-radius:50%;background:linear-gradient(135deg,#f4c45e,#e39b2e);color:#fff;border:7px solid #fff;display:flex;flex-direction:column;align-items:center;justify-content:center;font-weight:800;box-shadow:0 14px 34px rgba(0,0,0,.2);transform:rotate(10deg)}.badge b{font-size:64px;line-height:1}.badge span{font-size:34px;letter-spacing:4px}
.nm{position:absolute;left:60px;right:60px;text-align:center;font-family:'Montserrat',Arial,sans-serif;font-weight:800;line-height:1.22;color:#2a1520}`;
const page = (w, h, body) => `<!doctype html><meta charset=utf-8><style>:root{--w:${w}px;--h:${h}px}${CSS}</style><body><div class=bk></div>${body}</body>`;
const pg2 = (x) => page(1080, 1920, `<div style="position:absolute;left:0;top:285px;width:1080px;height:1350px">${x}</div>`); // the 4:5 layout centred on a full 9:16 canvas
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const work = path.join(HERE, 'work'); fs.rmSync(work, { recursive: true, force: true }); fs.mkdirSync(work, { recursive: true });
const shot = (html, w, h, name) => { const f = path.join(work, name + '.html'); fs.writeFileSync(f, html); const png = path.join(work, name + '.png'), jpg = path.join(work, name + '.jpg');
  execFileSync(process.env.CHROME_PATH || '/usr/bin/google-chrome', ['--headless=new', '--no-sandbox', '--disable-gpu', '--hide-scrollbars', '--force-device-scale-factor=2', `--window-size=${w},${h}`, '--virtual-time-budget=4000', `--screenshot=${png}`, 'file://' + f], { stdio: 'ignore' });
  execFileSync('ffmpeg', ['-y', '-v', 'error', '-i', png, '-vf', `scale=${w * 2}:${h * 2}:flags=lanczos`, '-q:v', '2', path.join(work, name + '.x2.jpg')]); execFileSync('ffmpeg', ['-y', '-v', 'error', '-i', png, '-vf', `scale=${w}:${h}:flags=lanczos`, '-q:v', '3', jpg]); return 'data:image/jpeg;base64,' + fs.readFileSync(jpg).toString('base64'); };
const THEMES = [['NEW IN', "Today's pick", 'SHOP NOW'], ['10% OFF', 'first order', 'CODE WELCOME10'], ["TODAY'S", 'special pick', 'SHOP NOW'], [cbLine || 'CASHBACK', 'on every order', 'alvax.in']];
let imgs = [], cap = '', name = '', pid = '';
const logoUrl = 'file://' + path.join(ROOT, '.github/voicereel/assets/logo.png');
const WA_SVG = '<svg viewBox="0 0 24 24" width="36" height="36" fill="#fff"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2zm5.8 14.2c-.2.7-1.4 1.3-2 1.3-.5.1-1.1.1-1.8-.1-.4-.1-1-.3-1.7-.6-3-1.3-4.9-4.3-5-4.5-.1-.2-1.2-1.6-1.2-3s.8-2.1 1-2.4c.3-.3.6-.3.8-.3h.6c.2 0 .4 0 .6.5l.9 2.1c.1.2.1.4 0 .5l-.4.6-.4.4c-.1.2-.3.4-.1.7.2.3.8 1.3 1.7 2.1 1.1 1 2.1 1.3 2.4 1.5.3.1.5.1.7-.1l1-1.2c.2-.3.4-.2.7-.1l2 .9c.3.2.5.2.6.3.1.2.1.8-.1 1.5z"/></svg>';
// same look as the reels: logo top-right, WhatsApp number at the bottom, full photo, short label with a yellow script word
const OV = `<div style="position:absolute;right:40px;top:262px;width:104px;height:104px;border-radius:50%;overflow:hidden;background:#fff;border:4px solid #fff;box-shadow:0 6px 22px rgba(0,0,0,.28)"><img src="${logoUrl}" style="width:100%;height:100%;object-fit:cover"></div><div style="position:absolute;left:50%;transform:translateX(-50%);top:1556px;white-space:nowrap;display:flex;align-items:center;gap:12px;background:#fff;border-radius:99px;padding:10px 24px 10px 12px;box-shadow:0 6px 22px rgba(0,0,0,.28);font:800 40px/1 'Montserrat',Arial,sans-serif;color:#0f3a4d"><i style="width:56px;height:56px;border-radius:50%;background:#25d366;display:grid;place-items:center">${WA_SVG}</i>89715 92040</div>`;
const LABS = [['The look', 'Stunning'], ['The colour', 'Gorgeous'], ['The fit', 'Beautiful'], ['The style', 'Perfect'], ['The detail', 'Lovely']];
const KW = [[/embroider/, 'Embroidery'], [/hand ?work|handwork|hand embellish/, 'Hand work'], [/sequin/, 'Sequin shine'], [/mirror/, 'Mirror work'], [/zari/, 'Zari work'], [/print/, 'Printed'], [/dupatta/, 'With dupatta'], [/pocket/, 'With pockets'], [/stretch/, 'Stretchable'], [/lining/, 'Lined'], [/cotton/, 'Pure cotton'], [/silk/, 'Silky feel'], [/georgette/, 'Georgette'], [/rayon/, 'Soft rayon'], [/velvet/, 'Velvet'], [/leather/, 'Leather']];
const SCR = ['Stunning', 'Gorgeous', 'Beautiful', 'Perfect', 'Lovely'];
const labFor = (pk, i) => { const h = ((pk.p && (pk.p.description || pk.p.desc || '')) + ' ' + pk.name).toLowerCase(), hit = KW.filter((k) => k[0].test(h)).map((k) => k[1]), nm = String(pk.name).replace(/\([^)]*\)/g, ' ').replace(/[^\p{L}\p{N}\s&'-]/gu, ' ').replace(/\s+/g, ' ').trim().split(' ').slice(0, 3).join(' ');
  return [hit.length ? hit[(i + Math.floor(Date.now() / 864e5)) % hit.length] : (nm || 'New in'), SCR[(i + Math.floor(Date.now() / 864e5)) % SCR.length]]; };
const LP = `<div style="position:absolute;left:50%;transform:translateX(-50%);top:1690px;white-space:nowrap;background:#0f3a4d;color:#fff;border-radius:99px;padding:16px 38px;box-shadow:0 6px 22px rgba(0,0,0,.28);font:800 40px/1 'Montserrat',Arial,sans-serif;letter-spacing:.5px">&#128279; Link in bio</div>`;
const NS = `<div style="position:absolute;left:50%;transform:translateX(-50%);top:330px;white-space:nowrap;background:#ffd21f;color:#111;border-radius:14px;padding:18px 44px;box-shadow:0 6px 22px rgba(0,0,0,.3);font:900 72px/1 'Montserrat',Arial,sans-serif;letter-spacing:1px">NEW STOCK</div>`;
const photoPg = (pk, lab, story) => page(1080, 1920, `<div style="position:absolute;inset:0;background:#000 url('${pk.src}') center/cover no-repeat"></div>${story?LP:NS+LP}${OV}`);
if (MODE === 'story') {
  const pk = picks[0], lab = labFor(pk, new Date().getUTCHours() > 9 ? 1 : 0);
  imgs = [shot(photoPg(pk, lab, true), 1080, 1920, 's1')];
  name = 'Story: ' + pk.name; pid = pk.p.id;
} else {
  const n = picks.length;
  picks.forEach((pk, i) => imgs.push(shot(photoPg(pk, labFor(pk, i)), 1080, 1920, 'c' + i)));
  imgs.push(shot(page(1080, 1920, `<div class=big style="top:560px;font-size:150px;line-height:1.1">Shop<br>Now</div><div class=script style="top:980px;font-size:84px">Comment SHOP for the link</div><div class=nm style="top:1160px;font-size:52px;color:#7a2447">alvax.in<br>link in bio</div>${OV}`), 1080, 1920, 'c9'));
  name = 'Carousel: ' + picks.map((x) => x.name).join(' / ').slice(0, 60); pid = picks.map((x) => x.p.id).join(',');
  cap = `✨ This week's top picks from AlvaX\n\n${picks.map((x, i) => { const f = facts(x.p || x); return `${i + 1}. ${x.name}${f.price ? ' - ' + f.price : ''}${f.sizes.length ? ' (sizes ' + f.sizes.join(', ') + ')' : ''}`; }).join('\n')}\n\n${ctaLines()[0]}${cbLine ? '\n💰 ' + cbLine + ' in your wallet on every order' : ''}\n${ctaLines()[1]}\n${ctaLines()[2]}\n\n${[...new Set(picks.flatMap((x) => keywordHashtags(x.p || x).split(' ')).filter(Boolean))].slice(0, 10).join(' ')} #alvax #onlineshopping #fashion #newarrivals #shoponline #udupi #india`;
}
// Instagram cannot add music to picture posts through the API, so both are made as short videos with music.
const mus = fs.readdirSync(path.join(ROOT, 'music')).filter((f) => f.endsWith('.mp3')); const song = path.join(ROOT, 'music', mus[Math.floor(Math.random() * mus.length)]);
const out = path.join(work, 'out.mp4'), ff = (a) => execFileSync('ffmpeg', ['-y', '-v', 'error', ...a], { stdio: 'inherit' });
const cf = [...picks.map((_, i) => 'c' + i), 'c9'], jf = (i) => path.join(work, (MODE === 'story' ? 's1' : cf[i]) + '.x2.jpg');
if (MODE === 'story') { // 9 seconds, slow gentle zoom, music fades in and out
  ff(['-loop', '1', '-framerate', '30', '-t', '9', '-i', jf(0), '-i', song, '-filter_complex', "[0:v]scale=2160:3840:flags=lanczos,zoompan=z='min(1+0.0005*on,1.04)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1080x1920:fps=30,format=yuv420p[v];[1:a]atrim=0:9,afade=t=in:d=0.6,afade=t=out:st=7.8:d=1.2,volume=0.9[a]", '-map', '[v]', '-map', '[a]', '-t', '9', '-r', '30', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-maxrate', '4M', '-bufsize', '8M', '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', out]);
} else { // the 7 slides as a music slideshow reel
  const n = imgs.length, per = 2.4, inp = [], fl = [];
  imgs.forEach((_, i) => inp.push('-loop', '1', '-framerate', '30', '-t', String(per), '-i', jf(i)));
  inp.push('-i', song);
  imgs.forEach((_, i) => fl.push(`[${i}:v]scale=1080:1920:flags=lanczos,fps=30,setsar=1[s${i}]`));
  const total = n * per;
  fl.push(`${imgs.map((_, i) => `[s${i}]`).join('')}concat=n=${n}:v=1:a=0,format=yuv420p[v]`, `[${n}:a]atrim=0:${total},afade=t=in:d=0.6,afade=t=out:st=${total - 1.5}:d=1.5,volume=0.9[a]`);
  ff([...inp, '-filter_complex', fl.join(';'), '-map', '[v]', '-map', '[a]', '-t', String(total), '-r', '30', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-maxrate', '4M', '-bufsize', '8M', '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', out]);
}
const mp4 = fs.readFileSync(out); console.log('Video', (mp4.length / 1e6).toFixed(1), 'MB with music', path.basename(song));
const r = await adm({ action: 'socialAdd', kind: 'reel', story: MODE === 'story', img: imgs[0], cap, at: Date.now() - 1000, name, pid });
const CH = 525000, nn = Math.ceil(mp4.length / CH);
for (let i = 0; i < nn; i++) await adm({ action: 'socialVidPut', id: r.id, i, data: mp4.subarray(i * CH, (i + 1) * CH).toString('base64') });
await adm({ action: 'socialVidDone', id: r.id, n: nn });
console.log('Queued', r.id, name);
let st = '';
for (let k = 0; k < 40; k++) {
  await fetch(SITE + '/api/socialrun', { method: 'POST' }).catch(() => null); await sleep(k < 1 ? 4000 : 15000);
  const x = ((await adm({ action: 'socialGet' })).q || []).find((y) => y.id === r.id); st = x ? x.st : 'gone'; console.log('status', st, x && x.err ? x.err : '');
  if (st === 'posted') break; if (st === 'failed' || st === 'missed') { console.error('FAILED:', x.err); process.exit(2); }
}
if (st !== 'posted') { console.error('Not posted yet:', st); process.exit(3); }
fs.copyFileSync(path.join(work, MODE === 'story' ? 's1.jpg' : 'c0.jpg'), path.join(work, 'preview.jpg'));
