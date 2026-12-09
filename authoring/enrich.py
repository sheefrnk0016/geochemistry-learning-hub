"""Preserve equation shapes and figure panels as local image assets."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
import hashlib,json,re
import fitz
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];WORK=ROOT/'authoring/work';DOCS=ROOT/'docs'
def save(path,v):path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(v,ensure_ascii=False,separators=(',',':')))
def equation(text):
 words=re.findall(r'[A-Za-z]{3,}',text)
 return bool(re.search(r'[=∑∫≈≤≥λδΔ±√]',text)) and len([w for w in words if w.lower() not in ['log','exp','sin','cos','lnc','dml','dm','and']])<=2 and not re.search(r'\b(mass|where|when|since|mol|years|temperature|ratio|concentration)\b',text,re.I)
def asset(page,rect,path,max_width=1100):
 if path.exists():return
 rect=(fitz.Rect(rect)+(-3,-3,3,3))&page.rect
 if rect.is_empty or rect.width<2 or rect.height<2:return
 scale=min(3,max_width/rect.width)
 pix=page.get_pixmap(matrix=fitz.Matrix(scale,scale),clip=rect,alpha=False)
 im=Image.frombytes('RGB',[pix.width,pix.height],pix.samples);path.parent.mkdir(parents=True,exist_ok=True)
 im.save(path,'WEBP',quality=78,method=4)
def one(path):
 sid=path.stem;data=json.loads(path.read_text());result={};figures=0;equations=0
 with fitz.open(DOCS/'materials'/f'{sid}.pdf') as pdf:
  for p in data['pages']:
   page=pdf[p['number']-1];entry={'equations':{},'figures':[]};rects=[]
   for b in p['blocks']:
    if b.get('bbox') and equation(b.get('en','')):
     filename=f'visuals/{sid}/{p["number"]:04}-{b["id"]}.webp';asset(page,b['bbox'],DOCS/filename,1200)
     if (DOCS/filename).exists():entry['equations'][b['id']]=filename;equations+=1
   for image in page.get_images(full=True):
    for rect in page.get_image_rects(image[0]):
     if rect.width>100 and rect.height>65 and rect.get_area()>page.rect.get_area()*.018:rects.append(rect)
   # Vector charts frequently have many paths but no embedded raster image.
   drawing=page.get_drawings()
   if len(drawing)>=8:
    if len(drawing)>1500:rects.append(page.rect)
    else:
     for rect in page.cluster_drawings(drawings=drawing,x_tolerance=8,y_tolerance=8):
      if rect.width>page.rect.width*.28 and rect.height>page.rect.height*.12:rects.append(rect)
   # A scan has only OCR text; preserve the original page image inline as well.
   if p.get('ocr') and not p.get('blank') and not rects:rects=[page.rect]
   kept=[]
   for rect in sorted(rects,key=lambda x:-x.get_area()):
    if rect.is_empty or any((rect&k).get_area()>rect.get_area()*.75 for k in kept):continue
    kept.append(rect)
   for i,rect in enumerate(sorted(kept,key=lambda x:(x.y0,x.x0)),1):
    filename=f'visuals/{sid}/{p["number"]:04}-figure{i}.webp';asset(page,rect,DOCS/filename,1250)
    if (DOCS/filename).exists():entry['figures'].append({'id':f'fig{i}','image':filename,'bbox':[round(x,2) for x in rect]});figures+=1
   if entry['equations'] or entry['figures']:result[str(p['number'])]=entry
 save(WORK/'enrichment'/f'{sid}.json',result);return {'source':sid,'equations':equations,'figures':figures}
def main():
 paths=list((WORK/'sources').glob('*.json'));done=0;counts={'equations':0,'figures':0}
 with ThreadPoolExecutor(max_workers=2) as pool:
  futures={pool.submit(one,p):p for p in paths}
  for f in as_completed(futures):
   result=f.result();done+=1
   for k in counts:counts[k]+=result[k]
   if done%10==0 or done==len(paths):print(json.dumps({'done':done,'total':len(paths),**counts}),flush=True)
 save(WORK/'enrichment-report.json',counts)
if __name__=='__main__':main()
