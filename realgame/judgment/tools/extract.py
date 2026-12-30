"""Extract every number in the judgment rules' when/do lines, classify unit and evidence status."""
import re, os, json, glob, sys
J = sys.argv[1]; P96 = sys.argv[2]; OUT = sys.argv[3]
NUM = r'(?<![\w.\-])(\d+(?:\.\d+)?)(?![\w])'
TAG = re.compile(r'\[([^\]]*)\]')
def ident(path):
    t = open(path).read()
    m = re.search(r'## 1\. Identity\n(.*)', t)
    return (m.group(1) if m else '')
CLASSES = ['tank','assassin','marksman','artillery','thrower','controller','support','damage dealer','sniper']
def klass(line):
    l = line.lower()
    for c in CLASSES:
        if c in l: return {'thrower':'artillery','sniper':'marksman'}.get(c,c)
    return '?'
def unit_of(text, s, e):
    after = text[e:e+28].lower(); before = text[max(0,s-28):s].lower()
    a = after.lstrip()
    if re.match(r'^(\+\s*)?(-\s*\d+(\.\d+)?\s*)?tiles?\b', a) or re.match(r'^-\s*\d+(\.\d+)?\s*tiles?', a): return 'tiles'
    if re.match(r'^(-\s*\d+(\.\d+)?\s*)?%', a): return 'pct'
    if re.match(r'^(x|×)\s*(my |its |the |their |attack |super |main |own |enemy\'?s? |a |his |her )*(attack |super |main )?range', a): return 'xrange'
    if re.match(r'^(-\s*\d+(\.\d+)?\s*)?s\b', a) or re.match(r'^(-\s*\d+(\.\d+)?\s*)?(sec|second)', a): return 'sec'
    if re.match(r'^\+?\s*(of \d+ )?(ammo )?(bars?|ammo|shots?|shells?|bullets?|charges?)\b', a): return 'ammo'
    if re.match(r'^\+?\s*(or more |more )?(enemies|enemy|players?|mates?|teammates?|teams?|brawlers?|opponents?|allies)', a): return 'count'
    if re.match(r'^\+?\s*(power )?cubes?', a): return 'cubes'
    if re.match(r'^(x|×)', a): return 'mult'
    if re.match(r'^(deg|°)', a): return 'deg'
    if re.search(r'range\s*\+\s*$', before) or re.search(r'reach\s*\+\s*$', before): return 'tiles'
    if re.search(r'(ammo|bars?|notes|shadows|charges?|posts|fish|stacks?|bells?)\s*(<=|>=|<|>|=)\s*$', before): return 'ammo'
    if re.search(r'(vel|speed)\s*(<=|>=|<|>|~)?\s*$', before): return 'speed'
    if '.' in text[s:e] and float(text[s:e]) < 1.0001: return 'frac'
    if re.search(r'(hp|health)\s*(fraction\s*)?(<=|>=|<|>|=|below|above|under|over)?\s*$', before) or re.search(r'(<=|>=|<|>)\s*$', before) and re.match(r'^\s*', a) and float(text[s:e]) < 1.0001 and '.' in text[s:e]:
        return 'frac'
    if re.search(r'p\(hit\)\s*(<=|>=|<|>)\s*$', before): return 'prob'
    if re.search(r'(within|inside|beyond|past|than|over|under|at|to|from)\s*$', before) and float(text[s:e])<=15: return 'tiles?'
    return 'other'
def status(v, line, src, generic):
    # inline tag right after the value on the rule line
    for txt, where in ((line,'inline'), (src,'src')):
        for m in re.finditer(r'(?<![\w.])' + re.escape(v) + r'(?![\w])', txt):
            seg = txt[m.end(): m.end()+90]
            t = TAG.search(seg)
            if not t: continue
            # tag must come before the next ';' (same clause) for src
            pre = seg[:t.start()]
            if where == 'src' and (';' in pre or '->' in pre): continue
            if where == 'inline' and len(pre) > 30: continue
            k = t.group(1).lower()
            if 'guess' in k: return 'guess', t.group(1)
            if 'unconfirmed' in k: return 'unconfirmed', t.group(1)
            if 'confirmed' in k: return 'confirmed', t.group(1)
            if 'single' in k: return 'single', t.group(1)
            if 'inferred' in k: return 'guess', t.group(1)
            return 'other_tag', t.group(1)
    if generic: return 'guess', 'generic'
    return 'untagged', ''
rows = []
files = sorted(glob.glob(J + '/brawlers/*.md')) + sorted(glob.glob(J + '/shared/*.md'))
for f in files:
    name = os.path.basename(f)[:-3]; shared = '/shared/' in f
    cls = 'shared' if shared else klass(ident(f))
    p96 = os.path.join(P96, 'brawlers', name + '.md')
    p96t = open(p96).read() if (not shared and os.path.exists(p96)) else ''
    text = open(f).read()
    for blk in re.split(r'\n(?=### )', text)[1:]:
        head = blk.split('\n',1)[0]
        m = re.match(r'### (\S+)\s*\((P\d)[,;]?\s*([^)]*)\)', head)
        if not m: continue
        rid, pri, modes = m.groups()
        fields = dict(re.findall(r'^- (when|do|why|needs|covers|source):\s*(.*)$', blk, re.M))
        src = fields.get('source','')
        generic = bool(re.search(r'(numbers?|thresholds?|bands?|distances?|values?|timings?|cutoffs?|radius|hp line|counts?|all numbers|rest|windows?|times?)\s*(are\s*)?\[guess', src, re.I))
        for fld in ('when','do'):
            line = fields.get(fld,'')
            for mm in re.finditer(NUM, line):
                v = mm.group(1); s, e = mm.span(1)
                # skip names and mode tags
                ctx = line[max(0,s-2):e+3]
                if line[max(0,s-1):s]=='#' or re.search(r'\dv\d|8-Bit|R-T|P\d|Mr\.|\d[a-z]', line[max(0,s-1):e+2]): continue
                u = unit_of(line, s, e)
                st, tag = status(v, line, src, generic)
                frac = v.split('.')[1] if '.' in v else ''
                if st == 'untagged' and u in ('tiles','tiles?','sec','pct') and frac and frac not in ('5','0','25','75'):
                    st = 'game_stat'   # thirds etc: ranges and timings from the game tables (#96)
                elif st == 'untagged' and u == 'sec' and p96t and re.search(r'(?<![\w.])'+re.escape(v)+r'\s*s\b', p96t):
                    st = 'game_stat'
                rows.append(dict(needs=fields.get('needs',''), file=name, shared=shared, cls=cls, rule=rid, pri=pri, modes=modes.strip(), field=fld,
                                 value=v, unit=u, status=st, tag=tag, ctx=line[max(0,s-45):e+30], off=min(s,45)))
json.dump(rows, open(OUT,'w'), indent=0)
from collections import Counter
print(len(rows)); print(Counter(r['status'] for r in rows)); print(Counter(r['unit'] for r in rows))
print(Counter((r['unit'],r['status']) for r in rows).most_common(40))
