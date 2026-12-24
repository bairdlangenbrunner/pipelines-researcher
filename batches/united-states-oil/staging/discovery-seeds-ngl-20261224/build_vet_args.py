"""Build one vet-only launch script per chunk of the US NGL discovery queue (country-discovery args.vetQueue).

    python build_vet_args.py            # write work/run_vet_c1.js ... and vet_chunks.json
    python build_vet_args.py --status   # which candidates have a readable shard, by chunk
Run from the repo root. The rules start from the crude run's RULE text; only what differs for NGL is replaced.
"""
import ast, json, os, sys
D = 'batches/united-states-oil/staging/discovery-seeds-ngl-20261224'
STG = 'batches/united-states-oil/staging/discovery-ngl-20261224'
CHUNK = 26
src = open('batches/united-states-oil/staging/discovery-seeds-crude-20261222/build_vet_args.py').read()
CRUDE_RULE = next(ast.literal_eval(n.value) for n in ast.parse(src).body if isinstance(n, ast.Assign) and n.targets[0].id == 'RULE')  # read, never run

def have(slug):
    try:
        return bool(json.load(open(f'{STG}/discovery/vetted/{slug}.json')).get('class'))
    except (OSError, ValueError):
        return False

def sub(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)

RULE = sub(CRUDE_RULE, '## Crude run rules', '## Natural gas liquids (NGL) run rules')
RULE = sub(RULE, 'Name ends in "Oil Pipeline". Fuel is oil or condensate, exactly as an oil-tab roster row writes it.',
  'Fuel is "NGL" for raw mix, ethane, ethane-propane mix, butane or natural gasoline lines, "LPG" for a line that carries only propane, or propane and butane. "NGL, oil products" is only for a line that sources show also carries gasoline, diesel or jet fuel. '
  'Say which liquids it carries, and from which plants, in FuelSource when a source says so. A line that carries ethylene, propylene, ammonia, condensate, crude or natural gas is not an NGL row: say so and class it matched_existing or monitor. '
  'Name: a company system with several separate lines is one PipelineName plus a SegmentName per line, as the roster does for "Mid-America Pipeline System". Otherwise use the line\'s own short name, or its two end points, plus "NGL Pipeline", "Ethane Pipeline" or "Propane Pipeline".')
RULE = sub(RULE, 'GOIT_oil_ngl_snapshot_20261222.csv', 'GOIT_oil_ngl_snapshot_20261224.csv')
RULE += '''
- Many of these systems were renamed or sold (DCP to Phillips 66, EPIC NGL to Phillips 66, EnLink and Magellan and Medallion to ONEOK, Copano and others). Check old and new names against the roster before you call a line new.
- Two or more pipes in one corridor (loops): say in the notes which pipes the length counts. Give each pipe its own row only if the operator names it as its own line.
- Capacity: raw mix lines are often quoted in barrels per day after pumps are added. Give today's capacity with its year. Throughput or average volume is not capacity.
- Look at the newest annual report of the owner for current status and capacity, not only the old report that gave the lead.'''
HINT = {  # slug -> what to settle first
    'bangl-sweeny-texas-city-ngl-pipeline': 'part of P2679 BANGL or P6523 (the same pipeline name with a new SegmentName is right if it is a separate leg)',
    'seminole-ngl-pipeline': 'P2612 Seminole Red, which was converted to crude and may have gone back to NGL; there were two parallel Seminole pipes',
    'blue-line-ngl-pipeline': 'P6471, P6424 or the crude and products rows of Phillips 66; also whether the Wood River extension is its own proposed segment',
    'brown-line-ngl-pipeline': 'P6424 Chisholm or P6470 Conway Line',
    'medford-ponca-city-ngl-pipeline': 'P6423 North Lines',
    'white-cliffs-ngl-pipeline': 'the crude White Cliffs rows or P2632 (one of the twin pipes was converted, so an NGL segment can be a new row)',
    'texas-express-gathering-ngl-pipeline': 'P2693 or P2683 Texas Express',
    'demicks-lake-ngl-pipeline': 'P2688 or P7287 Elk Creek',
    'garden-creek-ngl-pipeline': 'P2688 or P2695 Bakken NGL',
    'stateline-sidney-ngl-pipeline': 'P2688 Stateline-to-Riverview Tioga Lateral',
    'west-texas-gateway-ngl-pipeline': 'P2694 or P2687 Lone Star Express',
    'hutchinson-medford-ngl-pipeline': 'P6423 North Lines or P6519 Sterling',
    'wattenberg-ngl-pipeline': 'P2692 Front Range or P7322 Overland Pass',
    'williams-conway-oklahoma-ngl-pipeline': 'P6470, P6471 or P6424',
    'sheridan-ngl-pipeline': 'P6332 South Texas NGL Pipeline System or P6530 Liberty',
    'justice-ngl-pipeline': 'P2694 Lone Star Express',
    'mariner-south-ngl-pipeline': 'one of two lines (Texas records also show a Mariner South 2 of about 69 miles)',
    'formosa-point-comfort-ethane-ngl-pipeline': 'P6500, P6484 or another ethane line to Point Comfort',
    'c2g-ethane-ngl-pipeline': 'P2684 EPIC Purity or P6484 Corpus Christi Chemical',
    'sweeny-lpg-ngl-pipeline': 'sweeny-ngl-pipeline, c2g-ethane-ngl-pipeline or P6480 EZ Line',
    'louisiana-pipeline-system-ngl-pipeline': 'lou-tex-ngl-pipeline, promix-ngl-pipeline or wilprise-ngl-pipeline, which have their own agents',
    'enterprise-port-arthur-ngl-pipeline': 'southeast-texas-port-arthur-ngl-pipeline, which has its own agent',
    'southeast-texas-port-arthur-ngl-pipeline': 'enterprise-port-arthur-ngl-pipeline, which has its own agent, or a products row',
    'river-parish-ngl-pipeline': 'P6497, P6490 or P6498 Cajun-Sibon, or P6518 Black Lake',
    'bayou-ethane-ngl-pipeline': 'P6488 Aegis',
    'cypress-ngl-pipeline': 'P6488 Aegis',
    'cochin-marcellus-lateral-ngl-pipeline': 'the Cochin row P0005 (same PipelineName with a new SegmentName is likely right)',
    'mariner-east-2x-ngl-pipeline': 'P2452 Mariner East 2 (a parallel pipe built separately can be a new segment; its miles must not already be in P2452)',
    'eastern-delivery-system-ngl-pipeline': 'P3828 Ambassador',
    'ella-brownsville-ngl-pipeline': 'P7272 or P6493',
}

def main():
    q = json.load(open(f'{STG}/discovery/queue.json'))['queue']
    slugs = [x['slug'] for x in q]
    assert len(set(slugs)) == len(slugs) and not set(HINT) - set(slugs), set(HINT) - set(slugs)
    ch = {f'c{i // CHUNK + 1}': q[i:i + CHUNK] for i in range(0, len(q), CHUNK)}
    if '--status' in sys.argv:
        for c, v in ch.items():
            miss = [x['slug'] for x in v if not have(x['slug'])]
            print(c, f'{len(v) - len(miss)}/{len(v)}', 'missing:', miss)
        return
    json.dump({c: [x['slug'] for x in v] for c, v in ch.items()}, open(f'{D}/vet_chunks.json', 'w'), indent=1)
    a = json.load(open(f'{STG}/args.json'))
    for k in ('seeds', 'strategies', 'seedIntro', 'seedSearch', 'seedBudget', 'extra', 'stopBeforeVet'):
        a.pop(k, None)
    a['vetRule'] = RULE
    js = open('.claude/workflows/country-discovery.js').read()
    old = "const A = (typeof args === 'string') ? JSON.parse(args) : (args || {})"
    assert js.count(old) == 1
    for c, v in ch.items():
        a['vetQueue'] = [{'slug': x['slug'], 'name': x['name'], 'note': (x.get('note') or '') +
                          (f" Settle first whether this is, or overlaps, {HINT[x['slug']]}." if x['slug'] in HINT else '')} for x in v if not have(x['slug'])]
        if a['vetQueue']:
            open(f'{STG}/work/run_vet_{c}.js', 'w').write(js.replace(old, 'const A = ' + json.dumps(a, ensure_ascii=False)))
        print(c, len(v), 'to vet:', len(a['vetQueue']), a.get('model'))

if __name__ == '__main__':
    main()
