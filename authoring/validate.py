"""Verify every source/page/block is retained; do not equate drafts with review."""
from pathlib import Path
import hashlib,json,re
ROOT=Path(__file__).resolve().parents[1];DOCS=ROOT/'docs';WORK=ROOT/'authoring/work'
def main():
 catalogue=json.loads((DOCS/'data/catalogue.json').read_text());coverage=json.loads((DOCS/'data/coverage.json').read_text());checks=0;pages=0;blocks=0
 assert len(catalogue['sources'])==198;assert len(catalogue['subjects'])==18;assert sum(len(s['paths']) for s in catalogue['sources'])==210
 for s in catalogue['sources']:
  assert hashlib.sha256((DOCS/s['pdf']).read_bytes()).hexdigest()==s['sha256'],s['id'];checks+=1
  original=json.loads((WORK/'sources'/f'{s["id"]}.json').read_text());built=[]
  for path in sorted((DOCS/'data/pages'/s['id']).glob('*.json')):built.extend(json.loads(path.read_text())['pages'])
  assert len(built)==len(original['pages'])==s['pages'],s['id'];assert [p['number'] for p in built]==list(range(1,s['pages']+1));checks+=2
  for o,p in zip(original['pages'],built):
   assert [(b['id'],b.get('en','')) for b in p['blocks']]==[(b['id'],b.get('en','')) for b in o['blocks']],(s['id'],p['number']);checks+=1
   for b in p['blocks']:
    if b.get('formulaImage'):assert (DOCS/b['formulaImage']).exists();checks+=1
    if b.get('reviewed'):assert b.get('zh') and b['status']=='reviewed';checks+=1
   for fig in p.get('figures',[]):assert (DOCS/fig['image']).exists();checks+=1
   pages+=1;blocks+=len(p['blocks'])
  assert (DOCS/s['cover']).exists();checks+=1
  for sid in s['subjects']:assert s['id'] in next(g for g in catalogue['subjects'] if g['id']==sid)['sources'];checks+=1
 assert pages==5829==coverage['totalPages'];assert blocks==coverage['totalBlocks'];checks+=2
 all_bytes=sum(p.stat().st_size for p in DOCS.rglob('*') if p.is_file());assert all_bytes<1024**3,'Published static files exceed 1 GiB';checks+=1
 assert max(p.stat().st_size for p in DOCS.rglob('*') if p.is_file())<100*1024**2;checks+=1
 result={'passed':True,'checks':checks,'subjects':18,'sourceEntries':210,'sources':198,'pages':pages,'blocks':blocks,'translatedPages':coverage['translatedPages'],'reviewedPages':coverage['reviewedPages'],'sizeMiB':round(all_bytes/1024**2,1),'complete':coverage['reviewedPages']==pages}
 (ROOT/'authoring/validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
