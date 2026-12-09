"""Package the static site and offline launcher, excluding caches and credentials."""
from pathlib import Path
import json,zipfile
ROOT=Path(__file__).resolve().parents[1]
def main():
 release=ROOT/'release';release.mkdir(exist_ok=True);dest=release/'geochemistry-learning-hub-offline.zip'
 paths=[p for p in (ROOT/'docs').rglob('*') if p.is_file()]+[ROOT/name for name in ['launcher.py','啟動學習室.command','README.md','ATTRIBUTIONS.md']]
 with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as archive:
  for p in sorted(paths):archive.write(p,Path('geochemistry-learning-hub')/p.relative_to(ROOT))
 with zipfile.ZipFile(dest) as archive:
  assert len(archive.namelist())==len(paths)
  assert archive.testzip() is None
 print(json.dumps({'path':str(dest),'files':len(paths),'sizeMiB':round(dest.stat().st_size/1024**2,1)}))
if __name__=='__main__':main()
