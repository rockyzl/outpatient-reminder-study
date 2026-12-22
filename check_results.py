"""Check all aggregate rows for both policies, eight dates and three budgets."""
from pathlib import Path
import json
root=Path(__file__).resolve().parent
db=json.loads((root/'comparison.json').read_text())
original=json.loads((root/'measured.json').read_text())
assert all(db['checks'].values())
for k,cap in db['capacity'].items():
    days=cap['daily']
    assert len(days)==8 and len(set(x['date'] for x in days))==8
    assert sum(d['total'] for d in days)==20509
    for group in ('free','quota'):
        for method,result in cap['total'][group].items():
            for name in ('hits','unknown','unknown_hits'):
                assert result[name]==sum(d[group][method][name] for d in days)
            for d in days:
                x=d[group][method]
                assert 0<=x['unknown_hits']<=x['unknown']<=int(k)
                assert x['unknown_hits']<=x['hits']<=int(k)
                if group=='quota': assert x['unknown']==round(int(k)*d['unknown']/d['total'])
            if group=='free' and method!='recent':
                assert result['hits']==original['capacity'][k]['counts'][method]
assert json.dumps(db,separators=(',',':')) in (root/'index.html').read_text()
assert (root/'index.html').read_bytes() == (root/'v3/index.html').read_bytes()
assert (root/'template.html').read_text().replace('__DATA__', json.dumps(db, separators=(',', ':'))) == (root/'index.html').read_text()
print('All aggregated results and demo data match.')
