"""Create cached Traditional Chinese drafts, retaining block-level provenance and review status.

This is not a semantic review. Drafts are explicitly identified in the published reader.
"""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import argparse, hashlib, json, re, threading, time, urllib.parse, urllib.request

ROOT=Path(__file__).resolve().parents[1];WORK=ROOT/'authoring/work'
CACHE=WORK/'translation-cache';OUT=WORK/'translations'
LOCK=threading.Lock();STATS={'requests':0,'blocks':0,'errors':0,'cached':0};STOP=threading.Event()
GLOSSARY={'放射生成同位素':'放射成因同位素','放射性成因同位素':'放射成因同位素','稀土元素':'稀土元素','同位素分餾作用':'同位素分餾','半條命':'半衰期','不和諧曲線':'不一致曲線','一致曲線圖':'諧和圖','等時線線':'等時線','地下水的年齡':'地下水年代','示踪':'示蹤','示踪劑':'示蹤劑','放射性衰減':'放射性衰變','速率常數':'速率常數','岩漿融化':'岩漿熔融','晶體分餾':'分離結晶','流體包裹體':'流體包裹體','電子微探針':'電子微探針','微量元素地球化學':'微量元素地球化學'}
TERMS={'fractional crystallization':'分離結晶','fractionation':'分餾','partial melting':'部分熔融','partition coefficient':'分配係數','trace elements':'微量元素','trace element':'微量元素','rare earth elements':'稀土元素','radiogenic isotopes':'放射成因同位素','radiogenic isotope':'放射成因同位素','radiogenic':'放射成因的','radioactive decay':'放射性衰變','decay constant':'衰變常數','half-life':'半衰期','isochron':'等時線','concordia':'諧和曲線','discordia':'不一致線','closure temperature':'封閉溫度','fission track':'核飛跡','groundwater':'地下水','isotope fractionation':'同位素分餾','mass spectrometry':'質譜法','mass spectrometer':'質譜儀','inductively coupled plasma':'感應耦合電漿','electron microprobe':'電子微探針','dissolved inorganic carbon':'溶解無機碳','total alkalinity':'總鹼度','alkalinity':'鹼度','saturation index':'飽和指數','activity coefficient':'活度係數','ionic strength':'離子強度','water-rock interaction':'水岩反應','nitrification':'硝化作用','denitrification':'脫硝作用','anammox':'厭氧氨氧化','nitrogen fixation':'固氮作用','chemosynthesis':'化學合成','hydrothermal':'熱液的','foraminifera':'有孔蟲','nannofossils':'超微化石','metamorphism':'變質作用','birefringence':'雙折射','extinction':'消光','solidus':'固相線','liquidus':'液相線','luminescence dating':'釋光定年','equivalent dose':'等效劑量','dose rate':'劑量率','sedimentation rate':'沉積速率','accuracy':'準確度','precision':'精密度','blank correction':'空白修正','standard deviation':'標準差','standard error':'標準誤','Rayleigh':'瑞利','mantle':'地函','crust':'地殼','melt':'熔體','igneous':'火成的','zircon':'鋯石','apatite':'磷灰石','garnet':'石榴子石','calcite':'方解石','aragonite':'霰石','plagioclase':'斜長石','feldspar':'長石','olivine':'橄欖石','pyroxene':'輝石','amphibole':'角閃石'}

def protect(text):
 replacements={}
 def add(value):
  token=f'GEOTERM{len(replacements):04}';replacements[token]=value;return token
 for en,zh in sorted(TERMS.items(),key=lambda x:-len(x[0])):
  text=re.sub(r'(?<![A-Za-z])'+re.escape(en)+r'(?![A-Za-z])',lambda _:add(zh),text,flags=re.I)
 # Chemical symbols and mathematical variable names must not become Chinese words.
 text=re.sub(r'(?<![A-Za-z])(?:[A-Z][a-z]?(?:[_₀-₉0-9]+[A-Za-z0-9]*)?|[a-z]_[A-Za-z0-9]+)(?![A-Za-z])',lambda m:add(m.group()),text)
 return text,replacements

def restore(text,replacements):
 for token,value in replacements.items():text=re.sub(re.escape(token),lambda _:value,text,flags=re.I)
 return text

def save(path,v):
 path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(v,ensure_ascii=False,separators=(',',':')));tmp.replace(path)

def key(text):return hashlib.sha256(('en-zh-TW-v1\n'+text).encode()).hexdigest()
def prose(text):return len(re.findall(r'[A-Za-z]',text))>=3
def normalize(text):
 for a,b in GLOSSARY.items():text=text.replace(a,b)
 return text.strip()

def request(text):
 text,replacements=protect(text)
 url='https://translate.googleapis.com/translate_a/single?'+urllib.parse.urlencode({'client':'gtx','sl':'en','tl':'zh-TW','dt':'t','q':text})
 for attempt in range(5):
  if STOP.is_set():raise RuntimeError('Translation stopped after repeated rate limits')
  try:
   req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 (Geochemistry learning material conversion)'})
   with urllib.request.urlopen(req,timeout=35) as response:data=json.load(response)
   result=''.join(x[0] or '' for x in data[0] if x)
   if not result.strip():raise ValueError('Empty translation response')
   with LOCK:STATS['requests']+=1
   return restore(result,replacements)
  except Exception as exc:
   if attempt==4:
    with LOCK:STATS['errors']+=1
    if getattr(exc,'code',None)==429:STOP.set()
    raise
   time.sleep(min(2**attempt*2,20))

def translate_group(items):
 """Markers keep original block identity; missing boundaries are retried individually."""
 q='\n\n'.join(f'GEOSEG{i:04}\n{text}' for i,(_,text) in enumerate(items))
 result=request(q)
 matches=list(re.finditer(r'GEO\s*SEG\s*(\d{4})',result,re.I))
 translated={}
 for i,m in enumerate(matches):
  number=int(m.group(1));end=matches[i+1].start() if i+1<len(matches) else len(result)
  if number<len(items):translated[number]=normalize(result[m.end():end])
 out={}
 for i,(h,text) in enumerate(items):
  zh=translated.get(i)
  if not zh:zh=normalize(request(text))
  entry={'enHash':h,'zh':zh,'status':'machine-draft','engine':'Google Translate en→zh-TW','reviewed':False}
  save(CACHE/f'{h}.json',entry);out[h]=entry
 return out

def translate_source(path):
 source=json.loads(path.read_text());sid=source['id'];missing={};entries={}
 for page in source['pages']:
  for b in page['blocks']:
   text=b.get('en','').strip()
   if not text:continue
   h=key(text)
   cache=CACHE/f'{h}.json'
   if cache.exists():entries[h]=json.loads(cache.read_text())
   elif not prose(text):
    entries[h]={'enHash':h,'zh':text,'status':'notation-preserved','engine':'source notation','reviewed':False};save(cache,entries[h])
   else:missing[h]=text
 groups=[];group=[];length=0
 for h,text in missing.items():
  # Long paragraphs retain their identity; only their translation requests are split.
  if len(text)>3300:
   if group:groups.append(group);group=[];length=0
   chunks=[];remaining=text
   while remaining:
    pos=min(2800,len(remaining))
    if pos<len(remaining):pos=max(remaining.rfind('. ',0,pos)+1,remaining.rfind('\n',0,pos),pos//2)
    chunks.append(remaining[:pos]);remaining=remaining[pos:]
   try:
    zh=normalize('\n'.join(request(t) for t in chunks));entry={'enHash':h,'zh':zh,'status':'machine-draft','engine':'Google Translate en→zh-TW','reviewed':False};entries[h]=entry;save(CACHE/f'{h}.json',entry)
   except Exception as exc:entries[h]={'enHash':h,'zh':None,'status':'translation-error','error':str(exc),'reviewed':False}
   continue
  if group and length+len(text)+24>3300:groups.append(group);group=[];length=0
  group.append((h,text));length+=len(text)+24
 if group:groups.append(group)
 for g in groups:
  try:entries.update(translate_group(g))
  except Exception as exc:
   for h,_ in g:entries[h]={'enHash':h,'zh':None,'status':'translation-error','error':str(exc),'reviewed':False}
  save(OUT/f'{sid}.json',entries)
 with LOCK:
  STATS['blocks']+=len(entries);STATS['cached']+=len(entries)-len(missing)
 save(OUT/f'{sid}.json',entries)
 return {'source':sid,'blocks':len(entries),'new':len(missing),'untranslated':sum(not v.get('zh') for v in entries.values())}

def main():
 p=argparse.ArgumentParser();p.add_argument('--workers',type=int,default=4);p.add_argument('--source');args=p.parse_args()
 CACHE.mkdir(parents=True,exist_ok=True);OUT.mkdir(parents=True,exist_ok=True)
 paths=sorted((WORK/'sources').glob('*.json'))
 if args.source:paths=[x for x in paths if x.stem in args.source.split(',')]
 # Start with shorter teaching notes, then books. Never skip the long sources.
 paths.sort(key=lambda p:p.stat().st_size)
 started=time.time();done=0
 with ThreadPoolExecutor(max_workers=args.workers) as pool:
  jobs={pool.submit(translate_source,path):path for path in paths}
  for future in as_completed(jobs):
   done+=1
   try:result=future.result()
   except Exception as exc:result={'source':jobs[future].stem,'error':str(exc)}
   print(json.dumps({'done':done,'total':len(paths),'elapsed':round(time.time()-started),**result,**STATS},ensure_ascii=False),flush=True)
 save(WORK/'translation-report.json',{'sources':len(paths),'elapsed':round(time.time()-started),**STATS})

if __name__=='__main__':main()
