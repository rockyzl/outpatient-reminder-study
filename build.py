from pathlib import Path
import json
base=Path(__file__).resolve().parent
s=(base/'template.html').read_text()
results=json.loads((base/'comparison.json').read_text())
assert results['capacity']['100']['total']['free']['recent']['hits']==324
assert results['lag7']['hits']==310
assert s.count('__DATA__')==1
(base/'index.html').write_text(s.replace('__DATA__',json.dumps(results,separators=(',',':'))))
