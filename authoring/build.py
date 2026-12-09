"""Build every page and publish honest translation/review coverage."""
from pathlib import Path
import csv,hashlib,io,json,re,shutil
ROOT=Path(__file__).resolve().parents[1];WORK=ROOT/'authoring/work';DOCS=ROOT/'docs';CHUNK=20
def save(path,value):
 path.parent.mkdir(parents=True,exist_ok=True);temp=path.with_suffix('.tmp');temp.write_text(json.dumps(value,ensure_ascii=False,separators=(',',':')));temp.replace(path)
def key(text):return hashlib.sha256(('en-zh-TW-v1\n'+text).encode()).hexdigest()
def number_set(text):return set(re.findall(r'(?<!\w)\d+(?:\.\d+)?',text))
def main():
 inventory=json.loads((WORK/'inventory.json').read_text());review_path=ROOT/'authoring/content/reviews.json';reviews=json.loads(review_path.read_text()) if review_path.exists() else {}
 titles_path=ROOT/'authoring/content/titles.json';titles=json.loads(titles_path.read_text()) if titles_path.exists() else {}
 total={'totalPages':0,'translatedPages':0,'reviewedPages':0,'blankPages':0,'ocrPages':0,'totalBlocks':0,'translatedBlocks':0,'untranslatedBlocks':0,'flaggedPages':0,'sources':[],'version':1,'date':'2026-12-09','reviewDefinition':'逐頁核對原始版面、段落翻譯、公式、圖表、題目及註腳後，才能標記人工校核完成。'}
 for s in inventory['sources']:
  if s['id'] in titles:s['titleZh']=titles[s['id']]
  elif 'OpenStax' in s['title']:s['titleZh']='普通化學 Chemistry（OpenStax，2015）'
  elif 'PHREEQC' in s['title']:s['titleZh']='PHREEQC 第三版完整使用手冊與範例'
  s['kind']='原文書' if '原文書' in s['originalName'] else '研究論文' if '文章_' in s['originalName'] else '綜述' if '綜述_' in s['originalName'] else '專書／手冊' if '專書' in s['originalName'] else '課程教材'
  if s['id'] in ['S87','S96','S100','S110','S120']:
   s['kind']='跨領域方法講義';s['note']='原資料夾收錄的機率論教材，保留來源歸屬；內容不是岩石學講義。'
  data=json.loads((WORK/'sources'/f'{s["id"]}.json').read_text());translated=WORK/'translations'/f'{s["id"]}.json';translations=json.loads(translated.read_text()) if translated.exists() else {}
  enrich_path=WORK/'enrichment'/f'{s["id"]}.json';enrichment=json.loads(enrich_path.read_text()) if enrich_path.exists() else {}
  row={'id':s['id'],'pages':len(data['pages']),'translatedPages':0,'reviewedPages':0,'blankPages':0,'ocrPages':0,'totalBlocks':0,'translatedBlocks':0,'untranslatedBlocks':0,'flaggedPages':0};search=[];status_rows=[]
  for p in data['pages']:
   flags=[];page_review=reviews.get(f'{s["id"]}:{p["number"]}',{});page_blocks=[];visuals=enrichment.get(str(p['number']),{})
   for b in p['blocks']:
    b=dict(b);en=b.get('en','').strip()
    if en:
     h=key(en);t=translations.get(h)
     cache=WORK/'translation-cache'/f'{h}.json'
     if cache.exists():t=json.loads(cache.read_text())
     if t and t.get('zh'):b.update({'zh':t['zh'],'status':t['status'],'translationEngine':t.get('engine'),'reviewed':False})
     if b['id'] in visuals.get('equations',{}):
      b.update({'formulaImage':visuals['equations'][b['id']],'zh':en,'kind':'formula','status':'notation-preserved','reviewed':False})
     override=page_review.get('blocks',{}).get(b['id'])
     if override:
      if override.get('enHash')!=hashlib.sha256(en.encode()).hexdigest():raise ValueError(f'Stale review: {s["id"]}:{p["number"]}:{b["id"]}')
      b.update({'zh':override['zh'],'status':'reviewed','reviewed':True})
      if override.get('latex'):b['latex']=override['latex']
     row['totalBlocks']+=1
     if b.get('zh'):row['translatedBlocks']+=1
     else:row['untranslatedBlocks']+=1
     if b.get('zh') and not b.get('reviewed') and b['status']!='notation-preserved':
      missing=number_set(en)-number_set(b['zh'])
      if missing:flags.append(f'{b["id"]}：原文數值 {", ".join(sorted(missing))[:90]} 需對照翻譯及原圖。')
      if re.search(r'GEOTERM|GEOSEG',b['zh'],re.I):flags.append(f'{b["id"]}：翻譯標記未還原。')
    page_blocks.append(b)
   p={k:v for k,v in p.items() if k not in ['blocks','extractedBlocks','ocr']};p['blocks']=page_blocks;p['ocr']=bool(data['pages'][p['number']-1].get('ocr'))
   text_blocks=[b for b in page_blocks if b.get('en')]
   p['translated']=bool(text_blocks) and all(b.get('zh') for b in text_blocks)
   p['reviewed']=bool(page_review.get('complete')) and (p.get('blank') or bool(text_blocks) and all(b.get('reviewed') for b in text_blocks))
   p['flags']=flags;p['status']='reviewed' if p['reviewed'] else 'blank' if p.get('blank') else 'machine-draft' if p['translated'] else 'partial' if any(b.get('zh') for b in page_blocks) else 'untranslated'
   if page_review.get('explanation'):p['explanation']=page_review['explanation']
   p['figures']=visuals.get('figures',[])
   row['translatedPages']+=int(p['translated']);row['reviewedPages']+=int(p['reviewed']);row['blankPages']+=int(p.get('blank',False));row['ocrPages']+=int(p['ocr']);row['flaggedPages']+=int(bool(flags))
   search.append({'number':p['number'],'text':'\n'.join((b.get('en','')+'\n'+(b.get('zh') or '')) for b in page_blocks)})
   status_rows.append({'number':p['number'],'status':p['status'],'blocks':len(text_blocks),'translatedBlocks':sum(bool(b.get('zh')) for b in text_blocks),'reviewed':p['reviewed'],'flags':len(flags)})
   data['pages'][p['number']-1]=p
  for start in range(0,len(data['pages']),CHUNK):save(DOCS/'data/pages'/s['id']/f'{start//CHUNK+1:03}.json',{'source':s['id'],'pages':data['pages'][start:start+CHUNK]})
  save(DOCS/'data/search'/f'{s["id"]}.json',{'source':s['id'],'pages':search})
  save(DOCS/'data/status'/f'{s["id"]}.json',{'source':s['id'],'pages':status_rows})
  total['sources'].append(row)
  for k in ['translatedPages','reviewedPages','blankPages','ocrPages','totalBlocks','translatedBlocks','untranslatedBlocks','flaggedPages']:total[k]+=row[k]
  total['totalPages']+=row['pages']
  s['translatedPages']=row['translatedPages'];s['reviewedPages']=row['reviewedPages']
 save(DOCS/'data/catalogue.json',inventory);save(DOCS/'data/coverage.json',total)
 csv_path=DOCS/'data/coverage.csv';fields=list(total['sources'][0]);out=io.StringIO();writer=csv.DictWriter(out,fieldnames=fields);writer.writeheader();writer.writerows(total['sources']);csv_path.write_text('\ufeff'+out.getvalue())
 (DOCS/'.nojekyll').touch();(DOCS/'extended').mkdir(exist_ok=True)
 shutil.copyfile(ROOT.parent/'isotope-geochronology/release/index.html',DOCS/'extended/geochronology.html')
 if (ROOT/'ATTRIBUTIONS.md').exists():shutil.copyfile(ROOT/'ATTRIBUTIONS.md',DOCS/'ATTRIBUTIONS.md')
 print(json.dumps({k:v for k,v in total.items() if k!='sources'},ensure_ascii=False,indent=2))

if __name__=='__main__':main()
