"""Dependency-light Poppler extraction/OCR pipeline; preserves full original PDFs."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
import argparse,hashlib,json,os,re,shutil,subprocess,tempfile,xml.etree.ElementTree as ET
from PIL import Image
from extract import ROOT,LIBRARY,OLD,WORK,DOCS,ORDER,SHORT,DESCRIPTIONS,write_json,title,kind
NS={'p':'http://www.w3.org/1999/xhtml'}

def extract_one(item):
 sid,sha,paths=item;pdf=paths[0];dest=WORK/'sources'/f'{sid}.json'
 if dest.exists():data=json.loads(dest.read_text())
 else:
  run=subprocess.run(['pdftotext','-bbox-layout',str(pdf),'-'],capture_output=True,text=True,check=True)
  xml=re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]','',run.stdout)
  tree=ET.fromstring(xml);pages=[]
  for number,p in enumerate(tree.findall('.//p:page',NS),1):
   blocks=[]
   for b in p.findall('.//p:block',NS):
    text='\n'.join(' '.join(w.text or '' for w in line.findall('p:word',NS)) for line in b.findall('p:line',NS)).strip()
    if not text:continue
    text=re.sub(r'(\w)-\n([a-z])',r'\1\2',text)
    blocks.append({'id':f'b{len(blocks)+1:03}','kind':kind(text,12,12),'en':text,'zh':None,'bbox':[round(float(b.attrib[k]),2) for k in ['xMin','yMin','xMax','yMax']],'status':'untranslated'})
   chars=sum(len(''.join(b['en'].split())) for b in blocks)
   pages.append({'number':number,'label':str(number),'width':float(p.attrib['width']),'height':float(p.attrib['height']),'characters':chars,'lowText':chars<60,'blocks':blocks,'ocr':False,'blank':False,'status':'untranslated','reviewed':False,'originalPageAvailable':True})
  data={'id':sid,'sha256':sha,'pages':pages};write_json(dest,data)
 shutil.copyfile(pdf,DOCS/'materials'/f'{sid}.pdf')
 cover=DOCS/'covers'/sid
 if not cover.with_suffix('.jpg').exists():
  subprocess.run(['pdftoppm','-f','1','-l','1','-scale-to','320','-singlefile','-jpeg',str(pdf),str(cover)],capture_output=True,timeout=30)
 front='\n'.join(b['en'] for p in data['pages'][:5] for b in p['blocks'])
 license_name='CC BY 4.0' if re.search(r'Attribution 4\.0|creativecommons.org/licenses/by/4',front,re.I) else ('CC BY-NC-SA' if 'BY-NC-SA' in front else '依原出版者條款')
 rel=[str(p.relative_to(LIBRARY)) for p in paths];subject_ids=[f'g{ORDER.index(name)+1:02}' for name in dict.fromkeys(Path(x).parts[0] for x in rel)]
 meta={'id':sid,'sha256':sha,'title':title(pdf.name),'originalName':pdf.name,'paths':rel,'subjects':subject_ids,'pages':len(data['pages']),'bytes':pdf.stat().st_size,'pdf':f'materials/{sid}.pdf','cover':f'covers/{sid}.jpg','license':license_name}
 return meta,[(sid,p['number'],pdf) for p in data['pages'] if p['lowText'] and not p['ocr']]

def ocr(item):
 sid,number,pdf=item;cache=WORK/'ocr'/f'{sid}-{number:04}.json'
 if cache.exists():return item,json.loads(cache.read_text())
 with tempfile.TemporaryDirectory(prefix='geochem-ocr-') as folder:
  path=Path(folder)/'page'
  subprocess.run(['pdftoppm','-f',str(number),'-l',str(number),'-scale-to','2200','-singlefile','-gray','-png',str(pdf),str(path)],capture_output=True,check=True,timeout=70)
  with Image.open(path.with_suffix('.png')) as im:
   hist=im.convert('L').histogram();ink=sum(hist[:220])/sum(hist)
  if ink<0.00008:result={'text':'','blank':True,'ink':round(ink,7),'engine':'blank-image-check'}
  else:
   env={**os.environ,'OMP_THREAD_LIMIT':'1'}
   run=subprocess.run(['tesseract',str(path.with_suffix('.png')),'stdout','-l','eng','--psm','3'],capture_output=True,text=True,env=env,timeout=100)
   result={'text':run.stdout.strip(),'blank':False,'ink':round(ink,7),'engine':'tesseract-eng-2200px','error':run.stderr if run.returncode else None}
 write_json(cache,result);return item,result

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--ocr-workers',type=int,default=4);parser.add_argument('--skip-ocr',action='store_true');args=parser.parse_args()
 for p in [WORK/'sources',DOCS/'materials',DOCS/'covers']:p.mkdir(parents=True,exist_ok=True)
 old={x['sha256']:x['id'] for x in json.loads(OLD.read_text())};unique={};all_files=sorted(LIBRARY.rglob('*.pdf'))
 for p in all_files:unique.setdefault(hashlib.sha256(p.read_bytes()).hexdigest(),[]).append(p)
 items=[(old.get(sha,f'S{len(old)+i:03}'),sha,paths) for i,(sha,paths) in enumerate(unique.items(),1)]
 sources=[];low=[]
 with ThreadPoolExecutor(max_workers=6) as pool:
  jobs=[pool.submit(extract_one,item) for item in items]
  for f in as_completed(jobs):
   meta,pages=f.result();sources.append(meta);low+=pages
   if len(sources)%10==0 or len(sources)==len(items):print(json.dumps({'stage':'extract','done':len(sources),'total':len(items)}),flush=True)
 subjects=[]
 for i,name in enumerate(ORDER):
  sid=f'g{i+1:02}';rows=sorted([s for s in sources if sid in s['subjects']],key=lambda x:int(x['id'][1:]))
  subjects.append({'id':sid,'name':name,'short':SHORT[i],'description':DESCRIPTIONS[i],'sources':[s['id'] for s in rows],'entries':sum(sum(Path(x).parts[0]==name for x in s['paths']) for s in rows),'pages':sum(s['pages'] for s in rows),'prerequisites':[] if i==0 else ['g01'] if i==1 else ['g01','g02']})
 inventory={'version':1,'subjects':subjects,'sources':sorted(sources,key=lambda x:int(x['id'][1:])),'totals':{'subjects':len(subjects),'entries':len(all_files),'sources':len(sources),'pages':sum(s['pages'] for s in sources),'lowTextPages':sum(p['lowText'] for path in (WORK/'sources').glob('*.json') for p in json.loads(path.read_text())['pages'])},'created':'2026-12-09'}
 write_json(WORK/'inventory.json',inventory);write_json(DOCS/'data/catalogue.json',inventory)
 if args.skip_ocr:return
 print(json.dumps({'stage':'ocr-start','pages':len(low)}),flush=True)
 with ThreadPoolExecutor(max_workers=args.ocr_workers) as pool:
  jobs={pool.submit(ocr,item):item for item in low};done=0
  for f in as_completed(jobs):
   try:item,result=f.result()
   except Exception as exc:item=jobs[f];result={'text':'','blank':False,'error':str(exc),'engine':'failed'}
   sid,number,pdf=item;dest=WORK/'sources'/f'{sid}.json';data=json.loads(dest.read_text());p=data['pages'][number-1];p['ocr']=result;p['blank']=result.get('blank',False)
   original=' '.join(b['en'] for b in p['blocks'])
   if len(result.get('text','').strip())>len(original.strip())+25:
    p['extractedBlocks']=p['blocks'];texts=re.split(r'\n\s*\n',result['text'])
    p['blocks']=[{'id':f'b{i+1:03}','kind':'paragraph','en':t.strip(),'zh':None,'bbox':None,'status':'untranslated','fromOCR':True} for i,t in enumerate(texts) if t.strip()]
   if p['blank']:p['status']='blank'
   write_json(dest,data);done+=1
   if done%10==0 or done==len(low):print(json.dumps({'stage':'ocr','done':done,'total':len(low)}),flush=True)
 print('EXTRACTION_AND_OCR_DONE',flush=True)

if __name__=='__main__':main()
