#!/usr/bin/env python3
"""IBUYHOMES Stage 1: deterministic de-dup hash + hard buy-box gates + distress matrix.

Input : data/inventory_from_public.csv  (155 unique Memphis rows, 13 TAKE ZIPs)
        data/raw/*.txt                  (captures; mined for year built / type hints)
Output: ibuyhomes/stage1_candidates.csv, ibuyhomes/stage1_disqualified.csv
"""
import csv, re, glob, os, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ---------------------------------------------------------------- de-dup hash
SUFFIX = {
    'STREET':'ST','ST':'ST','AVENUE':'AVE','AVE':'AVE','AV':'AVE',
    'BOULEVARD':'BLVD','BLVD':'BLVD','ROAD':'RD','RD':'RD',
    'DRIVE':'DR','DR':'DR','LANE':'LN','LN':'LN','COURT':'CT','CT':'CT',
    'CIRCLE':'CIR','CIR':'CIR','PARKWAY':'PKWY','PKWY':'PKWY','PKY':'PKWY',
    'PLACE':'PL','PL':'PL','TERRACE':'TER','TER':'TER','TRAIL':'TRL','TRL':'TRL',
    'COVE':'CV','CV':'CV','WAY':'WAY','CAUSEWAY':'CSWY','EXTENSION':'EXT',
}
DIRECTIONAL = {'NORTH':'N','SOUTH':'S','EAST':'E','WEST':'W','N':'N','S':'S','E':'E','W':'W'}

def dedup_hash(address, zip5):
    """[HOUSE NUMBER] + [STANDARDIZED STREET NAME] + [5-DIGIT ZIP]
    Punctuation, unit designators and excess spaces stripped."""
    a = address.upper()
    a = re.sub(r'[.,\'"]', ' ', a)
    # strip unit designators: APT 1 / UNIT 56 / #6-A-27 / STE B
    a = re.sub(r'\b(APT|APARTMENT|UNIT|STE|SUITE|BLDG|BUILDING|LOT)\b.*$', ' ', a)
    a = re.sub(r'#\s*\S+', ' ', a)
    toks = [t for t in a.split() if t]
    if not toks:
        return ''
    num = toks[0]
    rest = toks[1:]
    out = []
    for i, t in enumerate(rest):
        if i == 0 and t in DIRECTIONAL:
            out.append(DIRECTIONAL[t]); continue
        if t in DIRECTIONAL and i == 1 and len(rest) > 2:
            out.append(DIRECTIONAL[t]); continue
        out.append(SUFFIX.get(t, t))
    return f"{num} {' '.join(out)} {zip5}".strip()

# ------------------------------------------------------- raw-capture mining
def parse_raw():
    """Mine year built + extra remarks from raw capture text, keyed by dedup hash."""
    built, extra = {}, {}
    for path in glob.glob(os.path.join(ROOT, 'data/raw/*.txt')):
        text = open(path, encoding='utf-8', errors='ignore').read()
        for m in re.finditer(r'\[([^\]]+?,\s*Memphis,\s*TN\s*(\d{5}))\]\((https?://[^\s)]+)\)', text):
            addr, zip5, url = m.group(1), m.group(2), m.group(3)
            h = dedup_hash(addr.split(',')[0], zip5)
            if not h:
                continue
            tail = text[m.end(): m.end() + 260]
            head = text[max(0, m.start() - 900): m.start()]
            yb = re.search(r'Built\s+((?:19|20)\d{2})', tail)
            if yb:
                built.setdefault(h, yb.group(1))
            # redfin: remarks sit in the block above the price line
            rm = re.search(r'([A-Z][^\n]{40,600}?)\n\$[\d,]+', head, re.S)
            if rm:
                cand = ' '.join(rm.group(1).split())
                if not cand.lower().startswith(('381', '- about', 'memphis')):
                    extra.setdefault(h, cand)
    return built, extra

# ------------------------------------------------------------- distress bank
# Full directive bank (config/keywords.json is the operator's directive, expanded).
# Matching is word-boundary based on normalised text, so "updated" does not trip
# "dated" and "as-is" still matches "as is".
PHYSICAL = ['as-is', 'as is', 'sold as is', 'as is where is', 'where-is', 'where is', 'needs work', 'tlc',
            'needs tlc', 'handyman', 'handyman special', 'fixer upper', 'fixer-upper', 'fixer',
            'sweat equity', 'bring tools', 'bring your tools', 'bring your contractor',
            'deferred maintenance', 'gut rehab', 'needs rehab', 'needs complete rehab', 'full renovation',
            'fire damage', 'water damage', 'roof leak', 'cosmetic updates', 'needs updating',
            'needs cosmetic', 'value add', 'great bones', 'original condition', 'dated', 'shell',
            'gutted', 'rough shape', 'rough condition', 'investor special']
FINANCING = ['cash only', 'will not pass fha', 'no fha', 'conventional or cash', 'cash or conventional only',
             'will not qualify for financing', 'non-warrantable', 'investor special', 'investors only',
             'hard money or cash', 'cash buyers only', 'proof of funds required', 'no financing',
             'cash offer only', 'conventional only', 'not financeable']
MOTIVATION = ['estate sale', 'probate', 'subject to probate', 'court approval', 'inherited', 'heirs selling',
              'motivated seller', 'highly motivated', 'bring all offers', 'make an offer', 'priced to sell',
              'priced below market', 'priced to move', 'must sell', 'vacant', 'immediate occupancy',
              'liquidating', 'portfolio liquidation', 'owner retiring', 'relocating', 'price drop',
              'price cut', 'price reduction', 'price reduced', 'new price', 'reduced', 'back on market',
              'short sale', 'pre-foreclosure', 'auction']


def _norm(text):
    return re.sub(r'[^a-z0-9]+', ' ', (text or '').lower()).strip()


def distress_hits(remarks, price_cut):
    blob = ' ' + _norm(remarks) + ' '
    hits = []
    for bank in (PHYSICAL, FINANCING, MOTIVATION):
        for kw in bank:
            k = _norm(kw)
            if k and (' ' + k + ' ') in blob and kw not in hits:
                hits.append(kw)
    if price_cut and price_cut.strip() and 'price drop' not in hits:
        hits.append('price drop')
    return hits

# ------------------------------------------------------------- type detection
def detect_type(address, remarks, beds):
    blob = f"{address} {remarks}".lower()
    if re.search(r'\b(manufactured|modular|mobile home|double wide|trailer)\b', blob): return 'MANUFACTURED'
    if re.search(r'\b(vacant land|vacant lot|unimproved|buildable lot|land only)\b', blob): return 'LAND'
    if re.search(r'\b(apt|apartment|unit|condo|condominium)\b|#', address.lower()): return 'CONDO'
    if re.search(r'\b(townhome|townhouse)\b', blob): return 'TOWNHOUSE'
    if re.search(r'\b(duplex|triplex|quadplex|fourplex|multi-?family|apartment building)\b', blob): return 'MULTI'
    if beds >= 5: return 'MULTI_5PLUS_SUSPECT'
    return 'SFR'

def main(argv=None):
    # Defaults reproduce the published 13-ZIP run in place. The flags exist so a
    # later ZIP can be screened into its own files without overwriting that run.
    import argparse
    ap = argparse.ArgumentParser(description="Stage 1 hard buy-box gates")
    ap.add_argument("--listings", default=os.path.join(ROOT, 'data/inventory_from_public.csv'))
    ap.add_argument("--probe", default=os.path.join(ROOT, 'reports/memphis_public_probe.csv'))
    ap.add_argument("--out-candidates", default=os.path.join(ROOT, 'ibuyhomes', 'stage1_candidates.csv'))
    ap.add_argument("--out-disqualified", default=os.path.join(ROOT, 'ibuyhomes', 'stage1_disqualified.csv'))
    args = ap.parse_args(argv)
    inv = list(csv.DictReader(open(args.listings)))
    probe = {r['address'] + '|' + r['zip']: r for r in csv.DictReader(open(args.probe))}
    built, extra = parse_raw()
    print(f"raw-mined year built: {len(built)} addresses | extra remarks: {len(extra)}")

    # ---- de-dup verification
    seen = collections.defaultdict(list)
    for r in inv:
        seen[dedup_hash(r['address'], r['zip'])].append(r['address'])
    collisions = {h: v for h, v in seen.items() if len(v) > 1}
    print(f"unique rows: {len(inv)} | distinct hashes: {len(seen)} | hash collisions: {len(collisions)}")
    for h, v in collisions.items():
        print("   COLLISION", h, v)

    passed, disq = [], []
    reasons = collections.Counter()
    for r in inv:
        addr, zip5 = r['address'], r['zip']
        h = dedup_hash(addr, zip5)
        pr = probe.get(f"{addr}|{zip5}", {})
        remarks = r['remarks'].strip() or extra.get(h, '')
        beds = int(float(r['beds'] or 0))
        sqft = int(float(r['sqft'] or 0))
        ask = float(r['ask'] or 0)
        arv_est = float(pr.get('arv_high') or 0)
        ptype = detect_type(addr, remarks, beds)
        yb = built.get(h, '')
        hits = distress_hits(remarks, r['price_cut'])

        fails = []
        # GATE 0
        if ptype in ('MANUFACTURED', 'LAND'): fails.append(f'G0 type={ptype}')
        elif ptype in ('CONDO', 'TOWNHOUSE'): fails.append(f'G0 {ptype} needs 2 in-complex comps')
        elif ptype == 'MULTI_5PLUS_SUSPECT': fails.append('G0 5+ beds / multi suspect')
        elif ptype == 'MULTI': fails.append('G0 multi-family (not 2-4 unit verified)')
        # GATE 1
        if beds <= 1: fails.append('G1 1-bed forbidden')
        elif beds == 2:
            if sqft < 900: fails.append(f'G1 2-bed {sqft}sf <900')
            elif arv_est and arv_est < 85000: fails.append(f'G1 2-bed ARV ${arv_est:,.0f} <85k')
            elif arv_est == 0: fails.append('G1 2-bed ARV unverified')
        if sqft > 4000: fails.append(f'G1 {sqft}sf >4000')
        # GATE 2 (provisional: zip-band ARV estimate, comps come in Stage 2)
        if arv_est and (arv_est < 75000 or arv_est > 500000):
            fails.append(f'G2 ARV ${arv_est:,.0f} out of bounds')
        if arv_est == 0: fails.append('G2 ARV unverified')
        # GATE 3
        if yb and int(yb) < 1950: fails.append(f'G3 built {yb} <1950 (TN)')
        # DISTRESS
        if not hits: fails.append('DIST no distress keyword matched')
        # SOURCE / ASSIGNABILITY
        blob = (remarks + ' ' + pr.get('notes', '') + ' ' + pr.get('assign_blockers', '')).lower()
        if re.search(r'\b(auction|auction\.com|hubzu|xome|hudhomestore|homepath|homesteps|reo|foreclosure auction|sheriff)\b', blob):
            fails.append('SRC auction/REO channel')
        if re.search(r'no wholesale|no assignment|assignment.{0,25}(not|will not)|no wholesalers|contract assignments', blob):
            fails.append('ASSIGN seller blocks assignment')

        rec = dict(address=addr, zip=zip5, hash=h, ask=ask, beds=beds, baths=r['baths'],
                   sqft=sqft, dom=r['dom'], year_built=yb, type=ptype, fsbo=r['fsbo'],
                   price_cut=r['price_cut'], source=r['source'], url=r['url'], agent=r['agent'],
                   arv_est=arv_est, band=pr.get('band', ''), remarks=remarks[:600],
                   distress='; '.join(hits), listings_for=r['listings_for'],
                   assignable=pr.get('assignable', ''), notes=pr.get('notes', ''))
        if fails:
            disq.append(dict(rec, fail=' | '.join(fails)))
            for f in fails: reasons[f.split(' ')[0] + ' ' + f.split(' ')[1]] += 1
        else:
            passed.append(rec)

    for path, data in ((args.out_candidates, passed), (args.out_disqualified, disq)):
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, 'w', newline='') as f:
            w = csv.DictWriter(f, fieldnames=list(data[0].keys()) if data else [])
            w.writeheader(); w.writerows(data)

    print(f"\nSTAGE 1 RESULT: {len(passed)} passed / {len(disq)} disqualified (of {len(inv)})")
    print("\nDisqualification reasons:")
    for k, v in reasons.most_common():
        print(f"   {v:4d}  {k}")
    print("\nYear built known on passed set:",
          sum(1 for p in passed if p['year_built']), "/", len(passed))
    print("\nPASSED (sorted by ask asc):")
    for p in sorted(passed, key=lambda x: x['ask']):
        print(f"  ${p['ask']:>8,.0f} | {p['address'][:34]:34s} {p['zip']} | {p['beds']}bd {p['sqft']:>4}sf | "
              f"yb={p['year_built'] or '?':>4} | {p['type']:9s} | FSBO={p['fsbo']:5s} | "
              f"cut={p['price_cut'] or '-':22s} | {p['distress'][:60]}")

if __name__ == '__main__':
    main()
