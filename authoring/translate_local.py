"""Finish uncached drafts with an offline English→Traditional Chinese Argos model.

No translation service requests are made by this script. All drafts remain unreviewed.
"""
from pathlib import Path
import argparse,collections,hashlib,json,re,time
import ctranslate2,sentencepiece
from translate import key,normalize,save,CACHE,OUT,WORK
from enrich import equation
ROOT=Path(__file__).resolve().parents[1]

def main():
 p=argparse.ArgumentParser();p.add_argument('--threads',type=int,default=6);p.add_argument('--batch',type=int,default=48);p.add_argument('--source');args=p.parse_args()
 model=ROOT/'.cache/argos-en-zt/translate-en_zt-1_9'
 tokenizer=sentencepiece.SentencePieceProcessor(model_file=str(model/'sentencepiece.model'))
 translator=ctranslate2.Translator(str(model/'model'),device='cpu',compute_type='int8',inter_threads=1,intra_threads=args.threads)
 paths=sorted((WORK/'sources').glob('*.json'));paths.sort(key=lambda p:p.stat().st_size)
 if args.source:paths=[p for p in paths if p.stem in args.source.split(',')]
 missing={};total=0
 for path in paths:
  data=json.loads(path.read_text())
  for page in data['pages']:
   for b in page['blocks']:
    text=b.get('en','').strip()
    if not text:continue
    total+=1;h=key(text)
    if not (CACHE/f'{h}.json').exists():missing.setdefault(h,text)
 print(json.dumps({'stage':'local-start','blocks':total,'uniqueMissing':len(missing)},ensure_ascii=False),flush=True)
 started=time.time();pending=[];parts={};required={};completed=0;tokens_done=0
 for h,text in missing.items():
  if not re.search(r'[A-Za-z]{3,}',text) or equation(text):
   save(CACHE/f'{h}.json',{'enHash':h,'zh':text,'status':'notation-preserved','engine':'source notation','reviewed':False});completed+=1;continue
  # Preserve all input tokens. Splitting caps request length, not source content.
  sentences=re.split(r'(?<=[.!?;])\s+(?=[A-Z0-9])|\n\s*\n',text)
  chunks=[]
  for sentence in sentences:
   if not sentence.strip():continue
   tokens=tokenizer.encode(sentence.replace('\n',' '),out_type=str)
   chunks.extend(tokens[i:i+180] for i in range(0,len(tokens),180))
  required[h]=len(chunks);parts[h]={}
  for index,tokens in enumerate(chunks):pending.append((h,index,tokens))
 print(json.dumps({'stage':'local-queued','segments':len(pending),'inputTokens':sum(len(x[2]) for x in pending)}),flush=True)
 # Similar lengths in a batch reduce padding while the block ids preserve order.
 pending.sort(key=lambda x:len(x[2]))
 for start in range(0,len(pending),args.batch):
  batch=pending[start:start+args.batch]
  decode_limit=max(40,max(len(x[2]) for x in batch)*4+16)
  results=translator.translate_batch([x[2] for x in batch],beam_size=2,max_batch_size=args.batch,max_input_length=0,max_decoding_length=decode_limit,repetition_penalty=1.1)
  for (h,i,tokens),result in zip(batch,results):
   zh=tokenizer.decode(result.hypotheses[0]);parts[h][i]=normalize(zh);tokens_done+=len(tokens)
   if len(parts[h])==required[h]:
    text='\n'.join(parts[h][n] for n in range(required[h]));save(CACHE/f'{h}.json',{'enHash':h,'zh':text,'status':'machine-draft','engine':'Argos Translate en→zt 1.9 / CTranslate2 int8','reviewed':False});del parts[h];completed+=1
  if start%(args.batch*10)==0 or start+args.batch>=len(pending):print(json.dumps({'stage':'local','segments':min(start+args.batch,len(pending)),'totalSegments':len(pending),'completeBlocks':completed,'elapsed':round(time.time()-started),'tokensPerSecond':round(tokens_done/max(1,time.time()-started))}),flush=True)
 for path in paths:
  data=json.loads(path.read_text());entries={}
  for page in data['pages']:
   for b in page['blocks']:
    text=b.get('en','').strip();h=key(text);cache=CACHE/f'{h}.json'
    if text and cache.exists():entries[h]=json.loads(cache.read_text())
  save(OUT/f'{path.stem}.json',entries)
 save(WORK/'translation-local-report.json',{'blocks':completed,'segments':len(pending),'elapsed':round(time.time()-started),'engine':'Argos en→zt 1.9'})
 print('LOCAL_TRANSLATION_DONE',flush=True)

if __name__=='__main__':main()
