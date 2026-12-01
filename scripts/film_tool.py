"""Local, offline video scaffolding, capture, continuous music and verification."""
import argparse,array,base64,concurrent.futures,contextlib,functools,hashlib,http.server,io,json,math,os,shutil,statistics,subprocess,sys,threading,time
from pathlib import Path
SKILL=Path(__file__).resolve().parents[1]
ASSETS=SKILL/'assets'

def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def write(p,v):Path(p).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
def run(args):return subprocess.run([str(a) for a in args],capture_output=True,check=True)
def profile(project=None):
 d=read(SKILL/'references/local-profile.json')
 if project and (project/'settings.json').exists():d.update(read(project/'settings.json'))
 return d

def tool(d,key):
 name=d.get(key,'');p=Path(name)
 if name and p.is_file():return str(p)
 found=shutil.which(key)
 if not found:raise FileNotFoundError(f'Missing {key}; select an existing runtime or install only the necessary trusted dependency.')
 return found

def probe(d,path):return json.loads(run([tool(d,'ffprobe'),'-v','error','-show_streams','-show_format','-of','json',path]).stdout)
def duration(d,path):return float(probe(d,path)['format']['duration'])
def load_plan(project):return read(project/'plan.json')

def check_plan(plan):
 assert plan.get('title') and plan.get('field') and plan.get('thesis'),'Plan needs title, field, thesis.'
 segments=plan['segments'];assert segments,'No segments.'
 cursor=0;ids=set();fps=plan.get('fps',30);assert isinstance(fps,int) and 1<=fps<=60
 for s in segments:
  assert s['id'] not in ids,'Duplicate scene id';ids.add(s['id'])
  assert abs(s['start']-cursor)<1e-7 and s['end']>s['start'],'Timeline must be contiguous and ordered.'
  assert abs(s['start']*fps-round(s['start']*fps))<1e-6 and abs(s['end']*fps-round(s['end']*fps))<1e-6,'Cuts must align with frames.'
  assert s['kind'] in ['scene','card','credits'];assert s.get('action') and s.get('meaning'),'Describe action and meaning before drawing.'
  if s['kind']=='scene':
   assert s.get('caption'),'Scene needs its explanation.'
   cs=s.get('caption_start',.25);ce=s.get('caption_end',s['end']-s['start']-1)
   assert 0<=cs<ce<=s['end']-s['start'],'Caption must stay inside its scene.'
  else:assert s.get('text'),'Cards need explicit text.'
  cursor=s['end']
 return cursor

def doctor():
 d=profile();result={'python':sys.executable,'music_exists':Path(d.get('music','')).is_file(),'output_root':d.get('output_root')}
 for key in ['ffmpeg','ffprobe']:
  try:result[key]=tool(d,key)
  except FileNotFoundError as e:result[key]=str(e)
 for module in ['PIL','playwright.sync_api']:
  try:__import__(module);result[module]='available'
  except ImportError:result[module]='missing'
 topics=[]
 for folder in d.get('approved_batches',[]):
  for p in Path(folder).glob('*/timeline.json'):
   try:topics.append(read(p)['title'])
   except (ValueError,KeyError):pass
 result['previous_topics']=sorted(set(topics));result['browser_note']='Chrome launch is checked by review/render; this command does not download software.'
 print(json.dumps(result,ensure_ascii=False,indent=2))

def energy(project,plan,d):
 music=Path(d.get('music',''))
 if not music.is_file():raise FileNotFoundError('Configured music file is missing. Use --music or restore the user-authorized file; no silent substitution.')
 end=check_plan(plan)
 if duration(d,music)+.01<end:raise ValueError('Music is shorter than film. Prepare a user-authorized continuous extension or choose a sufficient authorized source.')
 pcm=run([tool(d,'ffmpeg'),'-v','error','-i',music,'-t',end,'-af','highpass=f=35,lowpass=f=180','-ac','1','-ar','6000','-f','f32le','-']).stdout
 a=array.array('f');a.frombytes(pcm);values=[]
 for i in range(0,len(a),200):
  block=a[i:i+200];values.append(math.sqrt(sum(v*v for v in block)/max(1,len(block))))
 scale=sorted(values)[min(len(values)-1,int(len(values)*.93))] if values else 1
 values=[round(min(1,v/max(scale,1e-9)),4) for v in values]
 (project/'energy.js').write_text('window.ENERGY='+json.dumps(values)+';',encoding='utf-8')
 write(project/'music-source.json',{'path':str(music),'sha256':hashlib.sha256(music.read_bytes()).hexdigest(),'duration':end,'continuous':True,'edge_fades_only':True})

def init(project,plan_path,music=None):
 plan=read(plan_path);check_plan(plan)
 project.mkdir(parents=True,exist_ok=False)
 for n in ['review','renders','assets/canvas','assets/fonts']:(project/n).mkdir(parents=True)
 shutil.copytree(ASSETS/'canvas',project/'assets/canvas',dirs_exist_ok=True)
 shutil.copytree(ASSETS/'fonts',project/'assets/fonts',dirs_exist_ok=True)
 d=profile();
 if music:d['music']=str(Path(music).resolve())
 write(project/'settings.json',d);write(project/'plan.json',plan)
 (project/'scenes.js').write_text("// Write each scene from storyboard.md. Missing scenes intentionally fail instead of producing a text-only fake final.\nwindow.SCENES={};\n",encoding='utf-8')
 tags=['common.js','extras.js','richer.js','props-new.js']
 body='<!doctype html><html lang="zh-CN"><meta charset="utf-8"><style>@font-face{font-family:F;src:url("assets/fonts/NotoSansSC-VF.ttf");font-weight:100 900}html,body{margin:0;background:#101923;overflow:hidden}canvas{display:block;width:100vw;height:100vh}</style><canvas id="stage" width="1920" height="1080"></canvas><script src="plan.js"></script><script src="energy.js"></script>'
 body+=''.join('<script src="assets/canvas/'+n+'"></script>' for n in tags)+'<script src="scenes.js"></script><script src="assets/canvas/runtime.js"></script></html>'
 (project/'index.html').write_text(body,encoding='utf-8')
 sync_plan(project,plan,refresh_music=False)
 energy(project,plan,d);print('Project prepared; write scenes.js, then review. '+str(project),flush=True)

def sync_plan(project,plan=None,refresh_music=True):
 plan=plan or load_plan(project);check_plan(plan)
 write(project/'plan.json',plan)
 (project/'plan.js').write_text('window.PLAN='+json.dumps(plan,ensure_ascii=False)+';',encoding='utf-8')
 lines=['# '+plan['title'],'',plan['field']+'｜'+plan['thesis'],'','| 时间 | 字幕/主体字 | 物件与动作 | 理解什么 |','|---|---|---|---|']
 for s in plan['segments']:lines.append(f"| {s['start']}–{s['end']}s | {s.get('caption') or ' / '.join(s.get('text',[]))} | {s['action']} | {s['meaning']} |")
 (project/'storyboard.md').write_text('\n'.join(lines),encoding='utf-8')
 facts=plan.get('facts',[]);(project/'facts.json').write_text(json.dumps(facts,ensure_ascii=False,indent=2),encoding='utf-8')
 (project/'专家讲解稿.txt').write_text('\n\n'.join(s.get('caption') or ' / '.join(s.get('text',[])) for s in plan['segments']),encoding='utf-8')
 (project/'作品描述.txt').write_text(plan.get('description',plan['thesis']+'\n\n#'+plan['title']+' #知识分享'),encoding='utf-8')
 def stamp(t):
  v=round(t*1000);return f'{v//3600000:02}:{v//60000%60:02}:{v//1000%60:02},{v%1000:03}'
 subs=[]
 for s in plan['segments']:
  if s['kind']=='scene':subs.append((s['start']+s.get('caption_start',.25),s['start']+s.get('caption_end',s['end']-s['start']-1),s['caption']))
 (project/'中文字幕.srt').write_text('\n'.join(f'{i+1}\n{stamp(a)} --> {stamp(b)}\n{txt}\n' for i,(a,b,txt) in enumerate(subs)),encoding='utf-8')

 if refresh_music:energy(project,plan,profile(project))

class Handler(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
 def end_headers(self):self.send_header('Cache-Control','no-store');super().end_headers()
@contextlib.contextmanager
def page_context(project):
 from playwright.sync_api import sync_playwright
 srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(project)))
 threading.Thread(target=srv.serve_forever,daemon=True).start();d=profile(project);errors=[]
 try:
  with sync_playwright() as pw:
   browser=pw.chromium.launch(channel=d.get('browser_channel','chrome'),args=['--disable-lcd-text','--force-color-profile=srgb'])
   try:
    page=browser.new_page(viewport={'width':1920,'height':1080},device_scale_factor=1);page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(f'http://127.0.0.1:{srv.server_address[1]}/',wait_until='domcontentloaded',timeout=120000)
    page.wait_for_function('window.READY===true || window.STARTUP_ERROR',timeout=120000)
    problem=page.evaluate('window.STARTUP_ERROR || null')
    if problem:raise RuntimeError(problem)
    assert page.evaluate('PLAN')==load_plan(project),'plan.json and plan.js differ; run sync first.'
    yield page,errors
   finally:browser.close()
 finally:srv.shutdown();srv.server_close()

def capture(page,t,fmt='jpeg'):
 return base64.b64decode(page.evaluate('(a)=>{seek(a[0]);return document.querySelector("canvas").toDataURL("image/"+a[1],.98).split(",")[1]}',[t,fmt]))

def review(project,times=None,motion=None,tag='review'):
 from PIL import Image,ImageDraw,ImageChops
 plan=load_plan(project);check_plan(plan);times=times or [(s['start']+s['end'])/2 for s in plan['segments']]
 if motion:times=[motion[0]+(motion[1]-motion[0])*i/7 for i in range(8)]
 assert times and all(0<=t<plan['segments'][-1]['end'] for t in times)
 with page_context(project) as (page,errors):
  sheet=Image.new('RGB',(1920,math.ceil(len(times)/4)*270),'#101923');draw=ImageDraw.Draw(sheet)
  for i,t in enumerate(times):
   data=capture(page,t);(project/'review'/f'{tag}-{t:08.3f}.jpg').write_bytes(data);im=Image.open(io.BytesIO(data)).convert('RGB').resize((480,270),Image.Resampling.LANCZOS);x=i%4*480;y=i//4*270;sheet.paste(im,(x,y));draw.text((x+8,y+247),f'{t:.2f}s',fill='white')
  t=times[len(times)//2];a=capture(page,t,'png');capture(page,0);b=capture(page,t,'png');assert a==b,'Repeated seek is not deterministic.'
  page.evaluate('seek('+str(t)+')');native=Image.open(io.BytesIO(a)).convert('RGB');shot=Image.open(io.BytesIO(page.screenshot())).convert('RGB');assert ImageChops.difference(native,shot).getbbox() is None,'Canvas and browser view differ.'
  assert not errors,errors;sheet.save(project/'review'/f'{tag}.jpg',quality=94)
 write(project/'review'/f'{tag}.json',{'times':times,'page_errors':errors,'deterministic':True,'canvas_matches_screenshot':True,'scope':'Representative stills only; inspect the sheet visually. Not a full watch-through.'});print('Review: '+str(project/'review'/f'{tag}.jpg'),flush=True)

def fingerprint(project):
 h=hashlib.sha256(b'vibe-concept-video-render-v1');h.update(Path(__file__).read_bytes())
 paths=[project/'index.html',project/'plan.json',*project.glob('*.js'),*list((project/'assets').rglob('*'))]
 for p in sorted(set(paths)):
  if p.is_file():h.update(p.relative_to(project).as_posix().encode());h.update(p.read_bytes())
 return h.hexdigest()

def chunk(project,a,b,name):
 from PIL import Image,ImageChops
 plan=load_plan(project);fps=plan.get('fps',30);d=profile(project);lock=project/'renders'/('.'+name+'.lock')
 for _ in range(300):
  try:lock.mkdir();break
  except FileExistsError:time.sleep(1)
 else:raise RuntimeError('Output still locked by another renderer: '+name)
 try:
  signature={'fingerprint':fingerprint(project),'start':a,'end':b,'fps':fps,'frames':round((b-a)*fps)};audit=project/'review'/(name+'.json');out=project/'renders'/(name+'.mp4')
  if audit.exists() and out.exists() and all(read(audit).get(k)==v for k,v in signature.items()):print('REUSED '+name,flush=True);return
  temp=project/'renders'/(name+'.inprogress.mp4')
  with page_context(project) as (page,errors):
   moment=(a+b)/2;first=capture(page,moment,'png');capture(page,a);assert capture(page,moment,'png')==first
   page.evaluate('seek('+str(moment)+')');assert ImageChops.difference(Image.open(io.BytesIO(first)).convert('RGB'),Image.open(io.BytesIO(page.screenshot())).convert('RGB')).getbbox() is None
   proc=subprocess.Popen([tool(d,'ffmpeg'),'-v','error','-y','-f','image2pipe','-framerate',str(fps),'-i','-','-c:v','libx264','-threads','2','-crf','15','-preset','fast','-pix_fmt','yuv420p','-movflags','+faststart',str(temp)],stdin=subprocess.PIPE)
   try:
    frames=list(range(round(a*fps),round(b*fps)))
    for offset in range(0,len(frames),8):
     vals=page.evaluate('(ts)=>ts.map(t=>{seek(t);return document.querySelector("canvas").toDataURL("image/jpeg",.98).split(",")[1]})',[n/fps for n in frames[offset:offset+8]])
     for value in vals:proc.stdin.write(base64.b64decode(value))
    proc.stdin.close();assert proc.wait()==0;assert not errors,errors
   except BaseException:
    if proc.poll() is None:proc.kill();proc.wait()
    raise
  temp.replace(out);write(audit,{**signature,'page_errors':errors,'deterministic':True,'canvas_matches_screenshot':True});print('DONE '+name,flush=True)
 finally:lock.rmdir()

def mix(project,raw,out,a,b):
 d=profile(project);music=Path(d['music']);assert music.is_file(),'Music missing; no silent substitution.'
 D=b-a;fade=min(1,D/4);af=f'atrim=start={a}:end={b},asetpts=PTS-STARTPTS,afade=t=in:d={min(.2,D/4)},afade=t=out:st={D-fade}:d={fade},loudnorm=I=-19.5:TP=-1.8:LRA=11'
 temp=out.with_name(out.stem+'.inprogress.mp4')
 run([tool(d,'ffmpeg'),'-v','error','-y','-i',raw,'-i',music,'-map','0:v:0','-map','1:a:0','-af',af,'-c:v','copy','-c:a','aac','-b:a','256k','-ar','48000','-t',D,'-movflags','+faststart',temp]);temp.replace(out)

def rms(d,path,a,b):
 pcm=run([tool(d,'ffmpeg'),'-v','error','-ss',a,'-i',path,'-t',b-a,'-vn','-ac','1','-ar','12000','-f','f32le','-']).stdout;values=array.array('f');values.frombytes(pcm)
 return [math.sqrt(sum(v*v for v in values[i:i+3000])/3000) for i in range(0,len(values)-2999,3000)]

def verify(project,file,a,b):
 d=profile(project);plan=load_plan(project);fps=plan.get('fps',30);D=b-a;info=probe(d,file);v=next(s for s in info['streams'] if s['codec_type']=='video');au=next(s for s in info['streams'] if s['codec_type']=='audio')
 assert (v['width'],v['height'],v['avg_frame_rate'],int(v['nb_frames']))==(1920,1080,f'{fps}/1',round(D*fps))
 assert abs(float(v['duration'])-D)<.02 and abs(float(au['duration'])-D)<.1
 decoded=run([tool(d,'ffmpeg'),'-v','error','-i',file,'-f','null','-']);assert not decoded.stderr.strip(),decoded.stderr.decode(errors='replace')
 original=rms(d,d['music'],a,b);exported=rms(d,file,0,D);ratios=[y/x for i,(x,y) in enumerate(zip(original,exported)) if x>.001 and i*.25>=.5 and i*.25<D-1.5]
 continuity=None
 if ratios:
  median=statistics.median(ratios);continuity=min(ratios)/median;assert continuity>.5,'Unexpected audio dip relative to original music.'
 result={'title':plan['title'],'file':str(file),'duration':D,'frames':round(D*fps),'resolution':[1920,1080],'fps':fps,'decode_errors':[],'voice':False,'music':d['music'],'continuous_music_relative_min_rms':continuity,'visual_scope':'Technical checks and separately generated representative stills/motion frames; not a real-time full watch-through.'}
 write(project/'review'/(file.stem+'-delivery.json'),result);return result

def render(project,a=0,b=None,name='final',jobs=3):
 plan=load_plan(project);end=check_plan(plan);fps=plan.get('fps',30);b=end if b is None else b
 assert 0<=a<b<=end and abs(a*fps-round(a*fps))<1e-6 and abs(b*fps-round(b*fps))<1e-6
 assert name and '/' not in name and '\\' not in name and name not in ['.','..'],'Use a filename, not a path.'
 d=profile(project);music=Path(d['music']);assert music.is_file() and duration(d,music)+.01>=b
 saved=read(project/'music-source.json');assert abs(saved['duration']-end)<1e-6,'Timeline changed: run sync to refresh the music envelope.'
 assert saved['sha256']==hashlib.sha256(music.read_bytes()).hexdigest(),'Music changed: run music command to refresh the animation envelope.'
 lo=round(a*fps);hi=round(b*fps);size=30*fps;parts=[(f'{name}-part{i:03}',s/fps,min(s+size,hi)/fps) for i,s in enumerate(range(lo,hi,size))]
 def job(item):
  n,st,en=item
  for attempt in range(3):
   r=subprocess.run([sys.executable,str(Path(__file__).resolve()),'_chunk',str(project),str(st),str(en),n],capture_output=True)
   if not r.returncode:print(r.stdout.decode('utf-8',errors='replace').strip(),flush=True);return
  raise RuntimeError(r.stderr.decode('utf-8',errors='replace'))
 with concurrent.futures.ThreadPoolExecutor(max_workers=max(1,min(3,jobs))) as pool:list(pool.map(job,parts))
 concat=project/'renders'/(name+'-concat.txt');concat.write_text(''.join("file '"+(project/'renders'/(n+'.mp4')).as_posix().replace("'","'\\''")+"'\n" for n,st,en in parts),encoding='utf-8')
 raw=project/'renders'/(name+'-raw.mp4');run([tool(d,'ffmpeg'),'-v','error','-y','-f','concat','-safe','0','-i',concat,'-c','copy',raw]);out=project/'renders'/(name+'.mp4');mix(project,raw,out,a,b);result=verify(project,out,a,b)
 run([tool(d,'ffmpeg'),'-v','error','-y','-ss',min(15,(b-a)/2),'-i',out,'-frames:v','1',project/'封面.png']);print(json.dumps(result,ensure_ascii=False),flush=True)

def main():
 ap=argparse.ArgumentParser(description=__doc__);sub=ap.add_subparsers(dest='cmd',required=True)
 sub.add_parser('doctor')
 p=sub.add_parser('sync');p.add_argument('project',type=Path)
 p=sub.add_parser('init');p.add_argument('project',type=Path);p.add_argument('--plan',required=True,type=Path);p.add_argument('--music',type=Path)
 p=sub.add_parser('review');p.add_argument('project',type=Path);p.add_argument('--times',nargs='+',type=float);p.add_argument('--motion',nargs=2,type=float);p.add_argument('--tag',default='review')
 p=sub.add_parser('render');p.add_argument('project',type=Path);p.add_argument('--start',type=float,default=0);p.add_argument('--end',type=float);p.add_argument('--name',default='final');p.add_argument('--jobs',type=int,default=3)
 p=sub.add_parser('verify');p.add_argument('project',type=Path);p.add_argument('file',type=Path);p.add_argument('--start',type=float,default=0);p.add_argument('--end',type=float)
 p=sub.add_parser('music');p.add_argument('project',type=Path);p.add_argument('--music',required=True,type=Path)
 p=sub.add_parser('_chunk');p.add_argument('project',type=Path);p.add_argument('start',type=float);p.add_argument('end',type=float);p.add_argument('name')
 args=ap.parse_args()
 if args.cmd=='doctor':doctor();return
 args.project=args.project.resolve()
 if args.cmd=='sync':sync_plan(args.project)
 elif args.cmd=='init':init(args.project,args.plan,args.music)
 elif args.cmd=='review':review(args.project,args.times,args.motion,args.tag)
 elif args.cmd=='render':render(args.project,args.start,args.end,args.name,args.jobs)
 elif args.cmd=='verify':print(json.dumps(verify(args.project,args.file,args.start,args.end or check_plan(load_plan(args.project))),ensure_ascii=False))
 elif args.cmd=='music':
  d=profile(args.project);d['music']=str(args.music.resolve());write(args.project/'settings.json',d);energy(args.project,load_plan(args.project),d)
 elif args.cmd=='_chunk':chunk(args.project,args.start,args.end,args.name)
if __name__=='__main__':main()
