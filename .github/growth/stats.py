# Daily @alvax.in growth job (desmon, 14 Dec 2026: "monitor my Instagram for growth and change the reels day by day").
# Runs on GitHub alone. 1) asks the store for the account's and the last reels' numbers (read only, action igStats),
# 2) keeps a dated copy on branch growth-data (Instagram keeps no history for us), 3) scores each Challenge reel and
# nudges .github/challenge/tuning.json (hook weights, caption looks in rotation, music to skip), 4) writes REPORT.md.
# Never posts, deletes or changes anything on Instagram.
import os, sys, json, urllib.request, datetime, statistics, glob

GD = sys.argv[1]            # checkout of branch growth-data
TUNING = sys.argv[2]        # .github/challenge/tuning.json on main
PW = os.environ.get('ADMIN_PASSWORD', '')
SITE = 'https://alvaxpress.store'
N_HOOKS, N_LOOKS = 3, 8     # must match HOOKS_HI and LOOKS in .github/challenge/run.py
now = datetime.datetime.utcnow() + datetime.timedelta(hours=5, minutes=30)
today = now.date().isoformat()

def adm(body):
    r = urllib.request.Request(SITE + '/api/admin', data=json.dumps(body).encode(), method='POST', headers={
        'content-type': 'application/json', 'x-admin-password': PW, 'x-job': 'github', 'user-agent': 'Mozilla/5.0'})
    try: return json.loads(urllib.request.urlopen(r, timeout=90).read())
    except urllib.error.HTTPError as e: return {'error': e.read().decode()[:300]}
    except Exception as e: return {'error': str(e)[:300]}

s = adm({'action': 'igStats', 'n': 20})
alerts = []
if s.get('error'):
    alerts.append('Store could not read Instagram stats: ' + s['error'])
    s = {}
# account health (desmon, 14 Dec 2026: "ensure account is healthy, keep monitoring"): connection, token, permissions
h = adm({'action': 'socialCheck'})
if h.get('error'): alerts.append('Instagram connection problem: ' + str(h['error'])[:150])
else:
    if h.get('user') != 'alvax.in': alerts.append(f"Store is connected to @{h.get('user')}, not @alvax.in")
    for k in ('typedTokenExpires', 'postingTokenExpires'):
        if h.get(k) and h[k] != 'never': alerts.append(f'{k}: {h[k]}')
    miss = [p for p in ('instagram_content_publish', 'instagram_manage_insights') if p not in (h.get('perms') or [])]
    if miss: alerts.append('Token is missing: ' + ', '.join(miss))
    if s: s['health'] = h
q = adm({'action': 'socialGet'}).get('q') or []
fails = [x for x in q if x.get('st') == 'failed' and (x.get('done') or x.get('at') or 0) / 1000 > (datetime.datetime.utcnow() - datetime.timedelta(days=2)).timestamp()]
for x in fails[-3:]: alerts.append(f"Post failed: {x.get('name', '')[:60]} ({str(x.get('err', ''))[:100]})")
os.makedirs(os.path.join(GD, 'stats'), exist_ok=True)
if s: json.dump(s, open(os.path.join(GD, 'stats', today + '.json'), 'w'), indent=1)

# ---- history ----
snaps = []
for f in sorted(glob.glob(os.path.join(GD, 'stats', '*.json'))):
    try: snaps.append((os.path.basename(f)[:10], json.load(open(f))))
    except Exception: pass
posts = []
if os.path.exists(os.path.join(GD, 'posts.jsonl')):
    for l in open(os.path.join(GD, 'posts.jsonl')):
        try: posts.append(json.loads(l))
        except Exception: pass

# latest numbers for every media id seen in any snapshot (newer wins)
media = {}
for d, sn in snaps:
    for m in sn.get('media') or []:
        if not m.get('name') and media.get(m['id'], {}).get('name'): m['name'] = media[m['id']]['name']  # the store forgets old queue names
        media[m['id']] = m
by_name = {m['name'][:80]: m for m in media.values() if m.get('name')}
have_ins = any((m.get('ins') or {}).get('views') is not None for m in media.values())

def score(m):  # views (plays) when Instagram gives them; else likes + 3x comments
    ins = m.get('ins') or {}
    if have_ins and ins.get('views') is not None:
        return ins['views'] + 20 * (ins.get('saved') or 0) + 20 * (ins.get('shares') or 0)
    return (m.get('likes') or 0) + 3 * (m.get('comments') or 0)

def age_h(m):
    try: return (datetime.datetime.utcnow() - datetime.datetime.strptime(m['at'][:19], '%Y-%m-%dT%H:%M:%S')).total_seconds() / 3600
    except Exception: return 0

rows = []
for p in posts:
    m = by_name.get((p.get('name') or '')[:80])
    if m and age_h(m) >= 20: rows.append((p, m, score(m)))

# ---- health: did yesterday's (or today's, after 8 pm) challenge reel go out? ----
last = max((p.get('date', '') for p in posts), default='')
yday = (now.date() - datetime.timedelta(days=1)).isoformat()
if posts and last < yday: alerts.append(f'No Challenge reel logged since {last}.')
for d, sn in snaps[-1:]:
    if sn.get('insErr'): alerts.append('Account-level insights call failed (reel numbers may still be fine): ' + sn['insErr'][:120])

# follower drop
fc = [(d, (sn.get('account') or {}).get('followers_count')) for d, sn in snaps if (sn.get('account') or {}).get('followers_count') is not None]
if len(fc) >= 2 and fc[-1][1] < fc[-2][1] - 3: alerts.append(f'Followers fell {fc[-2][1]} -> {fc[-1][1]} since {fc[-2][0]}')
# ---- tuning ----
try: old = json.load(open(TUNING))
except Exception: old = {}
new = json.loads(json.dumps(old)); notes = []
if len(rows) >= 4:
    med = statistics.median([r[2] for r in rows]) or 1
    def avg(key, val): xs = [r[2] for r in rows if r[0].get(key) == val]; return (sum(xs) / len(xs) / med, len(xs)) if xs else (None, 0)
    hw = []
    for h in range(N_HOOKS):
        a, n = avg('hook', h)
        hw.append(1.5 if n < 2 else round(min(3.0, max(0.3, a)), 2))  # untried hooks still get a fair chance
    if hw != old.get('hook_weights'):
        new['hook_weights'] = hw; notes.append('hook weights ' + str(hw))
    keep = []
    for l in range(N_LOOKS):
        a, n = avg('look', l)
        if n < 2 or a >= 0.6: keep.append((l, a or 1))
    if len(keep) < 4:  # always keep at least 4 looks so every reel still looks different
        keep = sorted([(l, avg('look', l)[0] or 1) for l in range(N_LOOKS)], key=lambda x: -x[1])[:4]
    looks = sorted(l for l, _ in keep)
    if looks != (old.get('looks') or list(range(N_LOOKS))):
        new['looks'] = looks; notes.append('caption looks kept ' + str(looks))
    mus = {}
    for r in rows: mus.setdefault(r[0].get('music'), []).append(r[2] / med)
    avoid = sorted([k for k, v in mus.items() if k and len(v) >= 2 and sum(v) / len(v) < 0.5], key=lambda k: sum(mus[k]))[:3]
    if sorted(avoid) != sorted(old.get('music_avoid') or []):
        new['music_avoid'] = avoid; notes.append('music skipped ' + str(avoid))
if notes:
    new['updated'] = today; new['why'] = f'{len(rows)} challenge reels scored by ' + ('views+saves+shares' if have_ins else 'likes+comments')
    json.dump(new, open(TUNING, 'w'), indent=1)
    with open(os.path.join(GD, 'changes.md'), 'a') as f: f.write(f'- {today}: ' + '; '.join(notes) + f' ({new["why"]})\n')

# ---- report ----
acc = (snaps[-1][1].get('account') if snaps else None) or {}
L = [f'# @alvax.in daily growth report ({today}, {now:%H:%M} India)', '']
if alerts: L += ['## Alerts', *[f'- {a}' for a in alerts], '']
L += ['## Followers by day', '| Date | Followers | Following | Posts |', '|---|---|---|---|']
for d, sn in snaps[-14:]:
    a = sn.get('account') or {}; L.append(f"| {d} | {a.get('followers_count', '')} | {a.get('follows_count', '')} | {a.get('media_count', '')} |")
daily = (snaps[-1][1].get('daily') if snaps else None) or {}
if daily.get('reach'): L += ['', 'Account reach by day: ' + ', '.join(f"{x['d']}: {x['v']}" for x in daily['reach'])]
L += ['', '## Last posts', '| Posted (UTC) | Name | Likes | Comments | Views | Reach | Saves | Shares | Avg watch s |', '|---|---|---|---|---|---|---|---|---|']
for m in sorted(media.values(), key=lambda m: m.get('at', ''), reverse=True)[:20]:
    i = m.get('ins') or {}; w = i.get('ig_reels_avg_watch_time')
    L.append(f"| {m.get('at', '')[:16]} | [{(m.get('name') or m.get('cap') or '')[:50]}]({m.get('link', '')}) | {m.get('likes', '')} | {m.get('comments', '')} | {i.get('views', '')} | {i.get('reach', '')} | {i.get('saved', '')} | {i.get('shares', '')} | {round(w / 1000, 1) if w else ''} |")
L += ['', '## Tuning now', '```', json.dumps(new or {'note': 'default rotation (not enough data yet)'}, indent=1), '```']
open(os.path.join(GD, 'REPORT.md'), 'w').write('\n'.join(L) + '\n')
print('\n'.join(L))
print('TUNING_CHANGED=' + ('yes' if notes else 'no'))
