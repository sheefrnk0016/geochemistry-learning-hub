"""Preserve every source page and block; OCR low-text pages without dropping them."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import argparse, hashlib, json, os, re, shutil, subprocess, tempfile, time
try:
 import fitz
except ImportError:
 fitz=None

ROOT = Path(__file__).resolve().parents[1]
LIBRARY = Path('/Users/letterbee/Downloads/地球化學')
OLD = ROOT.parent/'isotope-geochronology/sources/inventory.json'
WORK = ROOT/'authoring/work'
DOCS = ROOT/'docs'
ORDER = [
 '普通化學甲上、下','地球化學導論、環境地球化學',
 '固體地球演化、地球化學資料分析','水質分析、環境地球化學',
 '碳酸鹽地球化學','認識海洋、海洋化學背景',
 '同位素地球化學','放射成因同位素地球化學',
 '同位素定年學、岩石年代學、核飛跡定年法、低溫定年學',
 '加速質譜儀術在地科之應用','第四紀沉積物定年法及實習',
 '地質微生物原理與技術、地下微生物生態系統','熱泉生態系統',
 '自然環境中的氮循環','岩象分析、變質岩石學',
 '微體古生物學導論及生物地層實作','第四紀沉積相關課程','地球化學實習、分析技術']
SHORT = ['普通化學','地球化學導論','固體地球與資料分析','水質與環境','碳酸鹽系統','海洋科學',
 '同位素地球化學','放射成因同位素','定年與熱年代學','加速器質譜','第四紀定年',
 '地質微生物','熱泉生態','氮循環','岩象與變質岩','微體古生物','第四紀沉積','分析技術實習']
DESCRIPTIONS = [
 '從原子、化學鍵與反應計量，走向熱力學、平衡與酸鹼。',
 '理解元素的來源、分布與遷移，把化學原理用在地球系統。',
 '從分配係數、熔融與結晶，追蹤固體地球的物質演化。',
 '由採樣與水質數據，理解水岩反應、物種分布與地球化學模型。',
 '連結溶解無機碳、鹼度與酸鹼平衡，讀懂碳酸鹽系統。',
 '從海洋結構、循環與生物作用，認識海洋化學的背景。',
 '用同位素比值、分餾與示蹤，追蹤水和物質的來源。',
 '理解衰變鏈與同位素系統，連結年代、來源與地球演化。',
 '辨別時鐘記錄的事件、封閉條件及年代的不確定度。',
 '理解加速器質譜如何量測稀有核種，並應用於地球科學。',
 '由輻射劑量、釋光與年代模型，建立沉積物的時間尺度。',
 '連結微生物代謝、電子傳遞與地下水中的元素循環。',
 '從熱液條件與化學能，理解熱泉生態系的物質與能量。',
 '認識氮庫、通量與生物轉化，追蹤環境中的氮。',
 '從光學礦物與岩石組織，判讀礦物組合及變質歷史。',
 '辨識微體化石，理解生物地層與古環境重建。',
 '整合沉積紀錄、地層與環境指標，解讀第四紀變化。',
 '由樣品前處理、儀器與校正，建立可靠的地球化學分析。']

def write_json(path, value):
 path.parent.mkdir(parents=True,exist_ok=True)
 temp=path.with_suffix(path.suffix+'.tmp');temp.write_text(json.dumps(value,ensure_ascii=False,separators=(',',':')));temp.replace(path)

def title(filename):
 return re.sub(r'^(原文書|文章|綜述|專書|研究報告)_','',Path(filename).stem).replace('_',' ').replace('完整本','').strip()

def kind(text, size, median):
 t=text.strip()
 if re.match(r'^(figure|fig\.?|table|圖|表)\s*[\dIVX]',t,re.I):return 'caption'
 if re.match(r'^(exercise|problem|question|practice|習題|問題)\b',t,re.I):return 'question'
 if re.match(r'^(references|bibliography|參考文獻)$',t,re.I):return 'heading'
 if len(t)<180 and size>median*1.2:return 'heading'
 if len(t)<350 and sum(t.count(c) for c in '=∑∫≈≤≥λδΔ±')>=2:return 'formula'
 if '\t' in t or len(re.findall(r'\S\s{3,}\S',t))>3:return 'table'
 return 'paragraph'

def ocr_page(source_id, number, pdf):
 cache=WORK/'ocr'/f'{source_id}-{number:04}.json'
 if cache.exists():return json.loads(cache.read_text())
 with fitz.open(pdf) as doc:
  page=doc[number-1]
  pix=page.get_pixmap(matrix=fitz.Matrix(2.5,2.5),colorspace=fitz.csGRAY,alpha=False)
  raw=pix.samples; ink=sum(v<220 for v in raw)/len(raw)
  if ink<0.00008:
   result={'text':'','blank':True,'ink':round(ink,7),'engine':'blank-image-check'}
  else:
   with tempfile.TemporaryDirectory(prefix='geochem-ocr-') as folder:
    image=Path(folder)/'page.png';pix.save(image)
    env={**os.environ,'OMP_THREAD_LIMIT':'1'}
    run=subprocess.run(['tesseract',str(image),'stdout','-l','eng','--psm','3'],capture_output=True,text=True,env=env,timeout=100)
    result={'text':run.stdout.strip(),'blank':False,'ink':round(ink,7),'engine':'tesseract-eng-180dpi','error':run.stderr if run.returncode else None}
 write_json(cache,result)
 return result

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--ocr-workers',type=int,default=4);args=parser.parse_args()
 for p in [WORK/'sources',DOCS/'materials',DOCS/'covers']:p.mkdir(parents=True,exist_ok=True)
 existing={x['sha256']:x['id'] for x in json.loads(OLD.read_text())}
 all_files=sorted(LIBRARY.rglob('*.pdf'));unique={}
 for p in all_files:
  sha=hashlib.sha256(p.read_bytes()).hexdigest();unique.setdefault(sha,[]).append(p)
 sources=[];low=[]
 for index,(sha,paths) in enumerate(unique.items(),1):
  sid=existing.get(sha,f'S{len(existing)+index:03}');pdf=paths[0]
  target=WORK/'sources'/f'{sid}.json'
  shutil.copyfile(pdf,DOCS/'materials'/f'{sid}.pdf')
  with fitz.open(pdf) as doc:
   if target.exists(): data=json.loads(target.read_text())
   else:
    pages=[]
    for n,page in enumerate(doc,1):
     raw=page.get_text('dict',sort=True);sizes=[s['size'] for b in raw['blocks'] if b['type']==0 for line in b['lines'] for s in line['spans']];sizes.sort();median=sizes[len(sizes)//2] if sizes else 12
     blocks=[];char_count=0
     for b in raw['blocks']:
      rect=[round(v,2) for v in b['bbox']]
      if b['type']==0:
       lines=[''.join(s['text'] for s in line['spans']) for line in b['lines']];text='\n'.join(lines).strip()
       if not text:continue
       text=re.sub(r'(\w)-\n([a-z])',r'\1\2',text)
       char_count+=len(''.join(text.split()));size=max([s['size'] for line in b['lines'] for s in line['spans']] or [median])
       blocks.append({'id':f'b{len(blocks)+1:03}','kind':kind(text,size,median),'en':text,'zh':None,'bbox':rect,'status':'untranslated'})
      elif b['type']==1 and b.get('width',0)>60 and b.get('height',0)>50:
       blocks.append({'id':f'b{len(blocks)+1:03}','kind':'image','bbox':rect,'status':'source-preserved','en':'','zh':None})
     pages.append({'number':n,'label':page.get_label() or str(n),'width':round(page.rect.width,2),'height':round(page.rect.height,2),'characters':char_count,'lowText':char_count<60,'blocks':blocks,'ocr':False,'blank':False,'status':'untranslated','reviewed':False})
    data={'id':sid,'sha256':sha,'pages':pages};write_json(target,data)
   thumb=doc[0].get_pixmap(matrix=fitz.Matrix(0.5,0.5),alpha=False)
   thumb.save(DOCS/'covers'/f'{sid}.webp')
   front='\n'.join(doc[n].get_text() for n in range(min(5,len(doc))))
   license_name='CC BY 4.0' if re.search(r'Attribution 4\.0|creativecommons.org/licenses/by/4',front,re.I) else ('CC BY-NC-SA' if 'BY-NC-SA' in front else '需依原出版者條款查閱')
   paths_rel=[str(p.relative_to(LIBRARY)) for p in paths]
   subject_ids=[f'g{ORDER.index(x)+1:02}' for x in dict.fromkeys(p.parts[0] for p in map(Path,paths_rel))]
   sources.append({'id':sid,'sha256':sha,'title':title(pdf.name),'originalName':pdf.name,'paths':paths_rel,'subjects':subject_ids,'pages':len(doc),'bytes':pdf.stat().st_size,'pdf':f'materials/{sid}.pdf','cover':f'covers/{sid}.webp','license':license_name})
  for page in data['pages']:
   if page['lowText'] and not page['ocr']:low.append((sid,page['number'],pdf))
  print(json.dumps({'stage':'extract','source':sid,'done':index,'total':len(unique),'pages':len(data['pages'])}),flush=True)
 subjects=[]
 for i,name in enumerate(ORDER):
  sid=f'g{i+1:02}';subject_sources=[s for s in sources if sid in s['subjects']]
  subjects.append({'id':sid,'name':name,'short':SHORT[i],'description':DESCRIPTIONS[i],'sources':[s['id'] for s in subject_sources],'entries':sum(sum(Path(x).parts[0]==name for x in s['paths']) for s in subject_sources),'pages':sum(s['pages'] for s in subject_sources),'prerequisites':[] if i==0 else ['g01'] if i==1 else ['g01','g02']})
 inventory={'version':1,'subjects':subjects,'sources':sorted(sources,key=lambda x:int(x['id'][1:])),'totals':{'subjects':len(subjects),'entries':len(all_files),'sources':len(sources),'pages':sum(s['pages'] for s in sources),'lowTextPages':len(low)},'created':'2026-12-09'}
 write_json(WORK/'inventory.json',inventory);write_json(DOCS/'data/catalogue.json',inventory)
 print(json.dumps({'stage':'ocr-start','pages':len(low)}),flush=True)
 completed=0
 with ThreadPoolExecutor(max_workers=args.ocr_workers) as pool:
  jobs={pool.submit(ocr_page,*item):item for item in low}
  for future in as_completed(jobs):
   sid,number,pdf=jobs[future]
   try:result=future.result()
   except Exception as exc:result={'text':'','blank':False,'error':str(exc),'engine':'failed'}
   target=WORK/'sources'/f'{sid}.json';data=json.loads(target.read_text());page=data['pages'][number-1]
   page['ocr']=result;page['blank']=result.get('blank',False)
   original=' '.join(b['en'] for b in page['blocks'])
   if len(result.get('text','').strip())>len(original.strip())+25:
    # Retain the extraction as well as OCR; never silently overwrite the source evidence.
    page['extractedBlocks']=page['blocks'];texts=re.split(r'\n\s*\n',result['text'])
    page['blocks']=[{'id':f'b{i+1:03}','kind':'paragraph','en':t.strip(),'zh':None,'bbox':None,'status':'untranslated','fromOCR':True} for i,t in enumerate(texts) if t.strip()]
   if page['blank']:page['status']='blank';page['reviewed']=False
   write_json(target,data);completed+=1
   if completed%10==0 or completed==len(low):print(json.dumps({'stage':'ocr','done':completed,'total':len(low)}),flush=True)
 print('EXTRACTION_AND_OCR_DONE',flush=True)

if __name__=='__main__':main()
