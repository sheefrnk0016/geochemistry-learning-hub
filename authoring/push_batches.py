"""Push a new large static library in bounded commits, preserving the initial snapshot."""
from pathlib import Path
import json,subprocess,time
ROOT=Path(__file__).resolve().parents[1]
def run(args,check=True):
 p=subprocess.run(args,cwd=ROOT,text=True,capture_output=True)
 if check and p.returncode:raise RuntimeError(p.stderr[-1500:])
 return p
def remote_head():
 p=run(['git','ls-remote','origin','refs/heads/main']);return p.stdout.split()[0] if p.stdout.strip() else None
def push():
 head=run(['git','rev-parse','HEAD']).stdout.strip()
 for attempt in range(3):
  p=run(['git','push','--porcelain','-u','origin','main'],False)
  if p.returncode==0 or remote_head()==head:return
  if attempt==2:raise RuntimeError(p.stderr[-1500:])
  time.sleep(5)
def commit(message):
 if run(['git','diff','--cached','--quiet'],False).returncode:
  run(['git','commit','--quiet','-m',message]);push()
def main():
 run(['git','config','http.version','HTTP/1.1']);run(['git','config','http.postBuffer',str(128*1024**2)])
 head=remote_head();current=run(['git','branch','--show-current']).stdout.strip()
 snapshot='codex/full-source-snapshot'
 has_snapshot=run(['git','show-ref','--verify','refs/heads/'+snapshot],False).returncode==0
 has_commit=run(['git','rev-parse','--verify','HEAD'],False).returncode==0
 if head is None and (not has_snapshot or not has_commit):
  if current!='main':raise RuntimeError('Unexpected local branch; refusing to change it')
  # The complete first commit remains addressable. --cached never removes work files.
  if not has_snapshot:
   run(['git','branch','-m',snapshot]);run(['git','checkout','--orphan','main'])
  run(['git','rm','-r','-f','--cached','--quiet','.'])
  base=['.gitignore','ATTRIBUTIONS.md','README.md','requirements.txt','launcher.py','啟動學習室.command','authoring','docs/.nojekyll','docs/index.html','docs/ATTRIBUTIONS.md','docs/assets','docs/covers','docs/data','docs/extended']
  run(['git','add','--',*base]);commit('Initialize bilingual reader, teaching models, source inventory and coverage')
  print(json.dumps({'stage':'reader-pushed'}),flush=True)
 else:push()
 for folder in ['docs/materials','docs/visuals']:
  untracked=run(['git','ls-files','--others','--exclude-standard','-z','--',folder]).stdout.split('\0');paths=[ROOT/p for p in untracked if p]
  groups=[];group=[];size=0
  for path in sorted(paths):
   n=path.stat().st_size
   if group and size+n>32*1024**2:groups.append(group);group=[];size=0
   group.append(path);size+=n
  if group:groups.append(group)
  for i,group in enumerate(groups,1):
   run(['git','add','--',*[str(p.relative_to(ROOT)) for p in group]])
   commit(f'Add {folder.split("/")[-1]} assets batch {i}')
   print(json.dumps({'stage':folder,'batch':i,'batches':len(groups),'files':len(group),'MiB':round(sum(p.stat().st_size for p in group)/1024**2,1)}),flush=True)
 print(json.dumps({'stage':'all-assets-pushed','commit':run(['git','rev-parse','HEAD']).stdout.strip(),'remote':remote_head()}),flush=True)
if __name__=='__main__':main()
