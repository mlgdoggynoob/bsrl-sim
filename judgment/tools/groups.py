import json, csv, os, sys, statistics as st
OUTD = sys.argv[1]   # the folder build.py wrote
from collections import defaultdict, Counter
T = json.load(open(os.path.join(OUTD, 'tunable.json')))
FAM = {'threat distance':'threat radius','target distance':'strike distance','fight distance':'fight band','band':'fight band',
       'range multiple':'fight band','margin':'reach margin','terrain distance':'cover and bush distance','bush distance':'cover and bush distance',
       'mate distance':'mate leash','gas distance':'macro distance','macro distance':'macro distance','self hp':'self hp cutoff',
       'enemy hp':'finish cutoff','mate hp':'mate hp cutoff','ammo':'ammo and resource gate','resource level':'ammo and resource gate',
       'timing':'timing'}
KNOB = {'threat radius':('scale',0.7,1.0,1.3,'how close a threat must be before a survival or defensive rule fires; too small reacts late, too big flees from fights it wins'),
 'strike distance':('scale',0.7,1.0,1.3,'how far a kill or ability rule reaches for a target; bounded below by wasting the chance and above by missing or overextending'),
 'fight band':('scale',0.7,1.0,1.3,'where the brawler stands while trading; guides only give words like edge of range, so +/-30 % of the guess covers inside-range to just outside it'),
 'reach margin':('offset',-1.0,0.0,1.0,'tiles added to an enemy reach (stay outside its range + N); one tile each way spans hugging the edge to a safe gap'),
 'cover and bush distance':('scale',0.7,1.0,1.3,'how far the brawler goes for a wall or bush; short trips keep tempo, long ones waste time'),
 'mate leash':('scale',0.7,1.0,1.3,'distance kept to a teammate (duo / trio); the sim regroup leash is 1.5-4 tiles, so this stays close to the guess'),
 'macro distance':('scale',0.7,1.0,1.3,'gas margins and map-level distances; the planner already uses 2-7 tiles from the poison, so +/-30 % stays inside sane play'),
 'self hp cutoff':('shift',-0.15,0.0,0.15,'own hp below which a rule disengages or above which it commits; 0.15 each way spans cautious to greedy without reaching nonsense like 0.05 or 0.95'),
 'finish cutoff':('shift',-0.15,0.0,0.15,'enemy hp below which a rule commits for the kill; the bot reads hp bars with some noise, so steps smaller than 0.05 are not worth testing'),
 'mate hp cutoff':('shift',-0.15,0.0,0.15,'teammate hp that triggers a heal, protect or save'),
 'ammo and resource gate':('shift',-1,0,1,'bars (or charges, notes, rage) needed before a rule commits; whole bars only, clamped to 0 and the brawler max'),
 'timing':('scale',0.5,1.0,2.0,'windows and waits in seconds; reaction times are the least known, so the range is widest (half to double)')}
g = defaultdict(list)
for x in T:
    fam = FAM.get(x['role'], 'case by case'); x['family'] = fam
    g[(x['cls'], fam)].append(x)
out = []
for (cls, fam), v in sorted(g.items()):
    vals = [float(x['value']) for x in v]
    rel = [float(x['value'])/x['range_tiles'] for x in v if x['unit']=='tiles' and x['range_tiles']]
    k = KNOB.get(fam)
    kid = f"K{len(out)+1:02d}"
    row = dict(knob=kid, cls=cls, family=fam, values=len(v), rules=len(set((x['file'],x['rule']) for x in v)),
               brawlers=len(set(x['file'] for x in v)) if cls!='shared' else 0,
               buildable_now=sum(1 for x in v if not x['needs_new'] and not x['needs_id']),
               needs_enemy_id=sum(1 for x in v if x['needs_id'] and not x['needs_new']),
               needs_new_perception=sum(1 for x in v if x['needs_new']),
               median_guess=round(st.median(vals),2), median_vs_own_range=round(st.median(rel),2) if rel else '',
               kind=k[0] if k else 'per value', lo=k[1] if k else '', start=k[2] if k else '', hi=k[3] if k else '',
               why=k[4] if k else 'odd units (speed, angle, damage multiple, hit chance): tuned one by one in stage 3 if the rule fires often, else left')
    out.append(row)
    for x in v: x['knob'] = kid
F = list(out[0].keys())
with open(os.path.join(OUTD, 'knobs.csv'),'w',newline='') as f:
    w = csv.DictWriter(f, F); w.writeheader(); w.writerows(out)
os.remove(os.path.join(OUTD, 'tunable.json'))
print(len(out), 'knobs;', sum(1 for r in out if r['kind']!='per value'), 'class knobs')
fams = Counter(); 
for r in out: fams[r['family']] += r['values']
print(fams)
print(Counter(r['cls'] for r in out if r['kind']!='per value'))
print('values on per-value', sum(r['values'] for r in out if r['kind']=='per value'))
