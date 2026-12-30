import json, re, csv, os, math, sys
RW, INFO, OUTD = sys.argv[1], sys.argv[2], sys.argv[3]   # rows.json, bsrl cfg/brawlers_info.json, output folder
from collections import Counter, defaultdict
rows = json.load(open(RW))
info = json.load(open(INFO))
OVR = {'Bo':'controller','Carl':'damage dealer','Chuck':'controller','Damian':'tank','Emz':'controller','Finx':'controller'}
def key(n): return re.sub(r'[^a-z0-9]','',n.lower()).replace('larrylawrie','larrylawrie')
def rng_tiles(n):
    d = info.get(key(n)); return round(d['attack_range']/64, 2) if d else None
TUNE_UNITS = {'tiles','tiles?','frac','pct','sec','ammo','xrange','mult','deg','speed','prob'}
def role(r):
    u = r['unit']; c = r['ctx']; i = r['off']; before = c[:i].lower()
    b25 = before[-38:]
    if u in ('tiles','tiles?'):
        if re.search(r'(range|reach)\s*\+\s*$', before): return 'margin'
        if re.search(r'gas|storm|poison|zone|ring', b25): return 'gas distance'
        if re.search(r'mate|teammate|ally|allies', b25): return 'mate distance'
        if re.search(r'bush', b25): return 'bush distance'
        if re.search(r'wall|cover|corner|choke|water|gap|edge|lane|line', b25): return 'terrain distance'
        if re.search(r'\d+(\.\d+)?\s*-\s*$', before) or re.search(r'^\s*-\s*\d', c[i+len(r['value']):] if i>=0 else ''): return 'band'
        return {'P0':'threat distance','P1':'threat distance','P2':'target distance','P3':'fight distance'}.get(r['pri'],'macro distance')
    if re.search(r'new:\w+\s*(<=|>=|<|>|=)\s*$', before[-40:]): return 'resource level'
    if u in ('frac','pct'):
        b = before[-34:]
        if re.search(r'p\(hit\)', b): return 'hit chance'
        cands = []
        for rx, name in ((r'charge|hyper\b|super meter', 'charge level'), (r'mate|ally|allies|teammate', 'mate hp'),
                         (r'self\.hp|my hp|\bme\b|\bi am\b|\bi\'m\b|own hp|my health|\bmy\b|mecha', 'self hp'),
                         (r'enemy|enemies|target|\bit\b|\bits\b|tank|diver|them|thrower|marksman|assassin|known|finish|kill|attacker|\bone\b', 'enemy hp')):
            for m in re.finditer(rx, b): cands.append((m.end(), name))
        if cands: return max(cands)[1]
        return 'self hp' if re.search(r'\bhp\b', b) else ('enemy hp' if r['pri']=='P2' else 'self hp')
    if u == 'sec': return 'timing'
    if u == 'ammo': return 'ammo'
    if u == 'xrange': return 'range multiple'
    if u == 'prob': return 'hit chance'
    return {'deg':'angle','speed':'speed','mult':'multiplier'}.get(u, 'other')
DEC = {'threat distance':'survive','self hp':'survive','target distance':'kill','fight distance':'position','macro distance':'macro','enemy hp':'kill','ammo':'kill','hit chance':'kill',
       'band':'position','margin':'position','terrain distance':'position','range multiple':'position','angle':'position','speed':'position',
       'mate distance':'team','mate hp':'team','gas distance':'macro','bush distance':'macro','timing':'timing','charge level':'timing','resource level':'timing','multiplier':'kill','other':'kill'}
def half(x): return round(x*2)/2
def rng(r, rl):
    v = float(r['value']); u = r['unit']
    if u in ('tiles','tiles?'):
        lo = max(0.5, min(half(v*0.7), v-0.5)); hi = min(12.0, max(half(v*1.3), v+0.5))
        return lo, hi, 'x0.7-1.3, at least 0.5 tile each way, capped at the 12-tile view'
    if u == 'frac':
        return round(max(0.05, v-0.15),2), round(min(0.95, v+0.15),2), '+/-0.15 hp'
    if u == 'pct':
        return max(5, v-15), min(95, v+15), '+/-15 points'
    if u == 'sec':
        return round(max(0.25, v*0.5),2), round(v*2,2), 'x0.5-2 (reaction times vary most)'
    if u == 'ammo':
        return max(0.0, v-1), v+1, '+/-1 bar'
    if u == 'xrange':
        return round(max(0.3, v-0.2),2), round(min(1.5, v+0.2),2), '+/-0.2 x range'
    if u == 'prob':
        return round(max(0.3, v-0.15),2), round(min(0.95, v+0.15),2), '+/-0.15'
    return round(v*0.5,2), round(v*1.5,2), 'x0.5-1.5'
out = []; n = 0
for r in rows:
    tunable = r['status'] in ('guess','untagged') and r['unit'] in TUNE_UNITS
    structural = r['status'] in ('guess','untagged') and not tunable
    if not (tunable or structural): continue
    cls = 'shared' if r['shared'] else OVR.get(r['file'], r['cls'])
    R = None if r['shared'] else rng_tiles(r['file'])
    rl = role(r) if tunable else 'structural'
    n += 1
    row = dict(id=f'V{n:04d}', file=r['file'], cls=cls, rule=r['rule'], pri=r['pri'], field=r['field'],
               value=r['value'], unit=r['unit'].rstrip('?'), role=rl, decision=DEC.get(rl,'-') if tunable else '-',
               needs_new='NEW:' in r['needs'], needs_id='enemy.id' in r['needs'], evidence='guess' if r['status']=='guess' else 'untagged', range_tiles=R, off=r['off'], context=re.sub(r'\s+',' ',r['ctx']).strip())
    if tunable:
        lo, hi, why = rng(r, rl); v = float(r['value'])
        note = why
        if row['unit']=='tiles' and R:
            note += f'; = {v/R:.2f} x own range {R}'
            if rl=='target distance' and v > R + 3: note += '; FLAG target well past own range'
        if row['unit']=='tiles' and v > 12: note += '; FLAG beyond the 12-tile view'
        row.update(lo=lo, start=r['value'], hi=hi, reasoning=note, group=f'{cls} | {rl}', block=f'{cls} | {DEC[rl]}')
    else:
        row.update(lo='', start=r['value'], hi='', reasoning='count / structure: keep, not tuned in the first pass', group='', block='')
    out.append(row)
os.makedirs(OUTD, exist_ok=True)
F = ['id','needs_new','needs_id','file','cls','rule','pri','field','value','unit','role','decision','block','group','evidence','lo','start','hi','range_tiles','reasoning','context']
with open(os.path.join(OUTD, 'values.csv'),'w',newline='') as f:
    w = csv.DictWriter(f, F); w.writeheader(); [w.writerow({k:x.get(k,'') for k in F}) for x in out]
T = [x for x in out if x['role']!='structural']
print('total', len(out), 'tunable', len(T), 'structural', len(out)-len(T))
print(Counter(x['evidence'] for x in T)); print(Counter(x['unit'] for x in T)); print(Counter(x['role'] for x in T)); print(Counter(x['decision'] for x in T))
print('rules with a tunable value', len(set((x['file'],x['rule']) for x in T)))
g = Counter(x['group'] for x in T); b = Counter(x['block'] for x in T)
print('groups', len(g), 'blocks', len(b)); print(sorted(b.items()))
print('flags', sum('FLAG' in x['reasoning'] for x in T))
json.dump(T, open(os.path.join(OUTD, 'tunable.json'),'w'))
