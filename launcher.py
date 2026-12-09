"""Run the offline edition at a stable origin so browser learning records persist."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import argparse,json,re,urllib.request,webbrowser

class Handler(SimpleHTTPRequestHandler):
 def send_head(self):
  self.remaining=None
  request_range=self.headers.get('Range','')
  if not request_range:return super().send_head()
  path=Path(self.translate_path(self.path))
  if not path.is_file():return super().send_head()
  match=re.fullmatch(r'bytes=(\d*)-(\d*)',request_range)
  if not match:return super().send_head()
  size=path.stat().st_size
  if not match[1] and match[2]:start=max(0,size-int(match[2]));end=size-1
  else:start=int(match[1] or 0);end=min(size-1,int(match[2]) if match[2] else size-1)
  if start>=size or start>end:
   self.send_response(416);self.send_header('Content-Range',f'bytes */{size}');self.end_headers();return None
  f=path.open('rb');f.seek(start);self.remaining=end-start+1
  self.send_response(206);self.send_header('Content-Type',self.guess_type(str(path)));self.send_header('Content-Range',f'bytes {start}-{end}/{size}');self.send_header('Accept-Ranges','bytes');self.send_header('Content-Length',str(self.remaining));self.end_headers();return f
 def copyfile(self,source,outputfile):
  if self.remaining is None:return super().copyfile(source,outputfile)
  try:
   while self.remaining:
    data=source.read(min(262144,self.remaining))
    if not data:break
    outputfile.write(data);self.remaining-=len(data)
  except (BrokenPipeError,ConnectionResetError):pass
 def log_message(self,format,*args):pass

def main():
 p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8766);p.add_argument('--no-open',action='store_true');args=p.parse_args()
 root=Path(__file__).resolve().parent/'docs';url=f'http://127.0.0.1:{args.port}/'
 try:server=ThreadingHTTPServer(('127.0.0.1',args.port),partial(Handler,directory=str(root)))
 except OSError:
  try:
   with urllib.request.urlopen(url+'data/catalogue.json',timeout=2) as response:data=json.load(response)
   if data.get('totals',{}).get('sources')==198:
    print('地球化學學習室已在執行：'+url)
    if not args.no_open:webbrowser.open(url)
    return
  except Exception:pass
  raise SystemExit(f'連接埠 {args.port} 已被其他程式使用，請關閉該程式後重試。')
 print('地球化學學習室：'+url+'\n請保持此視窗開啟；按 Control+C 結束。',flush=True)
 if not args.no_open:webbrowser.open(url)
 try:server.serve_forever()
 except KeyboardInterrupt:pass
 finally:server.server_close()

if __name__=='__main__':main()
