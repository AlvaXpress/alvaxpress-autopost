// Shared by the GSM tip reel and the "how to shop" guide reel: voice, render, upload to the store, wait for Instagram.
// Uses the same Reel Studio Kit as the product reels (.github/voicereel). DRY=1 makes the video only and posts nothing.
import fs from 'node:fs'; import path from 'node:path'; import { execFileSync } from 'node:child_process';
import { JOIN } from './caption.mjs';
const HERE = path.dirname(new URL(import.meta.url).pathname), ROOT = path.resolve(HERE, '../..'), KIT = path.join(ROOT, '.github/voicereel');
export const SITE = (process.env.SITE || 'https://alvaxpress.store').replace(/\/$/, '');
const PW = process.env.ADMIN_PASSWORD || '';
export const DRY = /^(1|yes|true)$/i.test(process.env.DRY || '');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

export const adm = async (b) => {
  if (!PW) throw new Error('ADMIN_PASSWORD secret is missing in GitHub.');
  let r; for (let k = 0; ; k++) { try { r = await fetch(SITE + '/api/admin', { method: 'POST', headers: { 'content-type': 'application/json', 'x-admin-password': PW, 'x-job': 'github' }, body: JSON.stringify(b) }); break; } catch (e) { if (k >= 3) throw e; console.log('store connection dropped (' + String(e.cause && e.cause.code || e.message) + '), trying again'); await new Promise((z) => setTimeout(z, 5000 * (k + 1))); } } /* the AI clips take ~10 min, so the store closes the idle connection: retry on a fresh one */
  const j = await r.json().catch(() => ({}));
  if (r.status === 423) { console.log('Emergency lock is ON - stopping.'); process.exit(0); }
  if (!r.ok) throw new Error((j.error || r.status) + '');
  return j;
};

// backup timers: stop if a reel with this name prefix already went out in the last `mins` minutes
export async function alreadyPosted(prefix, mins) {
  if (DRY || process.env.EVENT !== 'schedule') return false;
  const q = (await adm({ action: 'socialGet' })).q || [];
  const hit = q.find((x) => { const age = Date.now() - (x.done || x.at || 0); return x.kind === 'reel' && String(x.name || '').startsWith(prefix) && ['posted', 'processing', 'queued'].includes(x.st) && age >= 0 && age < mins * 6e4; });
  if (hit) console.log('Already posted recently - nothing to do.', JSON.stringify({ name: hit.name, st: hit.st }));
  return !!hit;
}

// royalty-free tracks with a credit line (the "ref-" tracks are left to the product reels)
const TRACKS = [['funk-it-up', 'Music: Funk It Up by Agus Alvarez (freetouse.com)'], ['happy-avanti', 'Music: Happy by Avanti (freetouse.com)'], ['eastbound', 'Music: Eastbound by Burgundy X (freetouse.com)'], ['journey', 'Music: Journey by Roa (chosic.com)'], ['happy-and-fun', 'Music: Happy and Fun by Alex-Productions (chosic.com)'], ['happy-clappy-ukulele', 'Music: Happy Clappy Ukulele by Shane Ivers (silvermansound.com)'], ['summer-madness', 'Music: Summer Madness by ROA (chosic.com)']];

export async function makeAndPost({ script, name, cap, work }) {
  const report = async (ok, err) => { if (DRY) return; try { await adm({ action: 'autoReport', ok, err, name, pid: '', slot: 'v' }); } catch (e) { console.log('could not report', e.message); } };
  try {
    const extra = (() => { try { return Object.entries(JSON.parse(fs.readFileSync(path.join(ROOT, 'music/credits.json'), 'utf8'))).map(([f, c]) => [f.replace(/\.mp3$/, ''), c]); } catch { return []; } })(), ALL = [...TRACKS, ...extra.filter(([f]) => !TRACKS.some((t) => t[0] === f))];
    const have = ALL.filter(([f]) => fs.existsSync(path.join(ROOT, 'music', f + '.mp3'))), [mf, credit] = have[Math.floor(Math.random() * have.length)];
    const mdir = path.join(KIT, 'assets/music'); fs.mkdirSync(mdir, { recursive: true }); fs.copyFileSync(path.join(ROOT, 'music', mf + '.mp3'), path.join(mdir, mf + '.mp3'));
    const proj = work; fs.rmSync(proj, { recursive: true, force: true }); fs.mkdirSync(proj, { recursive: true });
    try { fs.cpSync(path.join(KIT, 'assets/fonts'), path.join(proj, 'fonts'), { recursive: true }); } catch {}
    fs.writeFileSync(path.join(proj, 'script.json'), JSON.stringify({ ...script, music: mf + '.mp3' }, null, 1));
    execFileSync('python3', [path.join(KIT, 'scripts/voiceover.py'), proj, ...(process.env.SILENT ? ['--silent'] : [])], { stdio: 'inherit' });
    execFileSync('node', [path.join(KIT, 'scripts/render.mjs'), proj, '--fps', '30'], { stdio: 'inherit' });
    const LOGO = path.join(ROOT, '.github/fashion/alvax-logo-badge.png'); // AlvaX round badge, small at the left edge, beside the phone and clear of the title (desmon, 13 Dec 2026)
    execFileSync('ffmpeg', ['-y', '-v', 'error', '-i', path.join(proj, 'reel_v1.mp4'), '-i', LOGO, '-filter_complex', '[1:v]scale=150:150:flags=lanczos[lg];[0:v]unsharp=3:3:0.35[s];[s][lg]overlay=30:290:format=auto,format=yuv420p[v]', '-map', '[v]', '-map', '0:a?', '-c:v', 'libx264', '-preset', 'slow', '-profile:v', 'high', '-crf', '17', '-maxrate', '8M', '-bufsize', '16M', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-c:a', 'copy', '-movflags', '+faststart', path.join(proj, 'reel_small.mp4')]);
    const mp4 = fs.readFileSync(path.join(proj, 'reel_small.mp4')); console.log('Video bytes', mp4.length);
    if (mp4.length > 28e6) throw new Error('video too big');
    const fullCap = (cap + '\n\n' + credit + '\n\n' + JOIN).trim();
    fs.writeFileSync(path.join(proj, 'caption.txt'), fullCap);
    if (DRY) { console.log('DRY run: video made, nothing posted.\n---\n' + fullCap); return; }
    const coverOf = (f) => { let b = fs.readFileSync(f); for (const q of [4, 7, 10, 14]) { if (b.length < 600000) break; execFileSync('ffmpeg', ['-y', '-v', 'error', '-i', f, ...(q >= 10 ? ['-vf', 'scale=720:-2'] : []), '-q:v', String(q), f + '.s.jpg']); b = fs.readFileSync(f + '.s.jpg'); } return 'data:image/jpeg;base64,' + b.toString('base64'); }; // well under the store's 1 MB limit even after base64 (+33%)
    const cover = coverOf(path.join(proj, 'cover.jpg'));
    const add1 = await adm({ action: 'socialAdd', kind: 'reel', img: cover, cap: fullCap, at: Date.now() - 1000, name, pid: '' });
    const CH = 525000, n = Math.ceil(mp4.length / CH);
    for (let i = 0; i < n; i++) await adm({ action: 'socialVidPut', id: add1.id, i, data: mp4.subarray(i * CH, (i + 1) * CH).toString('base64') });
    await adm({ action: 'socialVidDone', id: add1.id, n });
    console.log('Uploaded', add1.id, 'in', n, 'pieces');
    let st = '';
    for (let k = 0; k < 14; k++) {
      await fetch(SITE + '/api/socialrun', { method: 'POST' }).catch(() => null); await sleep(k < 1 ? 5000 : 30000);
      const x = ((await adm({ action: 'socialGet' })).q || []).find((y) => y.id === add1.id); st = x ? x.st : 'gone'; console.log('status', st, x && x.err ? x.err : '');
      if (st === 'posted') break;
      if (st === 'failed' || st === 'missed') { await report(false, x.err || st); console.error('FAILED:', x.err); process.exit(2); }
    }
    if (st === 'posted') await report(true, ''); else await report(false, 'Instagram was still processing the video. It will be published when ready, check Instagram.');
  } catch (e) { console.error(e); await report(false, String(e && e.message || e)); process.exit(1); }
}
