"""Verify hyperlinks, sample exports and the frozen engineering inputs offline."""
from pathlib import Path
import csv, hashlib, json, re
from html.parser import HTMLParser
from urllib.parse import unquote, urlsplit
root=Path(__file__).resolve().parent
links=[]
class Parser(HTMLParser):
    def handle_starttag(self,tag,attributes):
        for k,v in attributes:
            if k in ('src','href'):links.append((source,v))
for source in root.rglob('*'):
    if not source.is_file() or any(x in source.parts for x in ('reportlib','__pycache__')):continue
    if source.suffix=='.html':Parser().feed(source.read_text(encoding='utf-8'))
    if source.suffix=='.md':
        links.extend((source,t) for t in re.findall(r'\]\(([^)\n]+)\)',source.read_text(encoding='utf-8')))
n=0
for source,href in links:
    url=urlsplit(href)
    if not url.path or url.scheme in ('http','https','data'):continue
    target=(source.parent/unquote(url.path)).resolve()
    assert target.is_relative_to(root) and target.exists(),(source.name,href)
    n+=1
def read(name):return json.loads((root/name).read_text(encoding='utf-8'))
def sha(name):return hashlib.sha256((root/name).read_bytes()).hexdigest()
assert read('cad/audit.json')['sha256']==sha('cad/AX500.step')
d=json.loads((root/'assets/data.js').read_text(encoding='utf-8').strip()[12:-1])
for k,f in [('drive','selection'),('audit','cad/audit'),('plate','plate'),('guide','guide')]:
    assert d[k]==read(f+'.json'),k
for case,rev in [('A',46),('B',-14)]:
    rows=list(csv.DictReader((root/f'checks/example-{case}.csv').open(encoding='utf-8-sig')))
    assert len(rows)==66 and float(rows[10]['reverse_um'])==rev and float(rows[10]['forward_um'])==50
    assert all(r['state_at_export']=='closed' and r['pass']==('true' if i>=22 else 'false') for i,r in enumerate(rows))
if (root/'SHA256SUMS.txt').exists():
    for line in (root/'SHA256SUMS.txt').read_text(encoding='utf-8').splitlines():
        digest,rel=line.split('  ',1)
        assert sha(rel)==digest,rel
print('PASS',n,'local references, frozen sources, two orders, available hashes')
