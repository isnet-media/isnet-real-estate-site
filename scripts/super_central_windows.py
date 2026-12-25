"""ISNET supermarket price collector for Windows (single EXE).

Double-click: installs for the current user, runs the first trial (Ashdod, then
the other cities), and registers a daily Windows scheduled task.
  --run        scheduled collection (used by the task)
  --status     show the last result
  --uninstall  remove the task and local files
  --selftest   build check, no network (used in GitHub Actions)

Everything is kept in %LOCALAPPDATA%\\ISNET\\SuperCollector (private to the user).
No code is ever run from a shared folder. The token is entered once in a masked
box, stored with Windows DPAPI, and is limited to the intake repository.
"""
import ctypes,datetime as dt,json,os,shutil,subprocess,sys,threading,time,traceback,webbrowser,zipfile
from pathlib import Path

APP_NAME='ISNET Super Collector'
TASK='ISNET\\Super Price Collector'
RUN_TIME='07:35'                      # Israel time, daily; missed runs start when the PC is next on
CACHE_DAYS=7;LOG_DAYS=60
BUNDLE=Path(getattr(sys,'_MEIPASS',Path(__file__).resolve().parents[1]))
sys.path.insert(0,str(BUNDLE/'scripts'))
import super_central_collect as cc
from super_central_intake import Intake,INTAKE
from super_central_registry import validate as validate_registry
REGISTRY_URL='https://raw.githubusercontent.com/isnet-media/isnet-real-estate-site/main/scripts/super-central/registry.json'
TOKEN_PAGE=('https://github.com/settings/personal-access-tokens/new?name=ISNET+Super+Collector'
 '&description=Upload+official+supermarket+price+files+to+isnet-super-intake+only&target_name=isnet-media&expires_in=366&contents=write')
REPO_PAGE='https://github.com/new?owner=isnet-media&name=isnet-super-intake&visibility=public&description=ISNET+supermarket+price+intake'

def home():return Path(os.environ.get('LOCALAPPDATA',Path.home()/'AppData/Local'))/'ISNET'/'SuperCollector'
def now():
 from zoneinfo import ZoneInfo
 return dt.datetime.now(ZoneInfo('Asia/Jerusalem'))

# ---------- Windows helpers ----------
MB_OK,MB_OKCANCEL,MB_YESNO=0,1,4;MB_ICONINFO,MB_ICONWARN,MB_ICONERR=0x40,0x30,0x10;MB_RTL=0x100000|0x80000
def box(text,kind=MB_OK|MB_ICONINFO):
 if os.name!='nt':print(text);return 1
 return ctypes.windll.user32.MessageBoxW(None,text,APP_NAME,kind|MB_RTL)

class _Blob(ctypes.Structure):_fields_=[('cbData',ctypes.c_uint32),('pbData',ctypes.POINTER(ctypes.c_char))]
def _blob(b):buf=ctypes.create_string_buffer(b,len(b));return _Blob(len(b),ctypes.cast(buf,ctypes.POINTER(ctypes.c_char))),buf
def protect(data,decrypt=False):
 """DPAPI, machine scope, so the scheduled task (no stored password) can read it.
 The file itself sits in the user's private profile folder."""
 crypt=ctypes.windll.crypt32;inp,_keep=_blob(data);out=_Blob()
 fn=crypt.CryptUnprotectData if decrypt else crypt.CryptProtectData
 args=(ctypes.byref(inp),None,None,None,None,0x1|(0 if decrypt else 0x4),ctypes.byref(out))
 if not fn(*args):raise OSError('DPAPI failed')
 try:return ctypes.string_at(out.pbData,out.cbData)
 finally:
  k=ctypes.windll.kernel32;k.LocalFree.argtypes=[ctypes.c_void_p];k.LocalFree(ctypes.cast(out.pbData,ctypes.c_void_p))
def save_token(t):(home()/'token.bin').write_bytes(protect(t.encode()))
def load_token():return protect((home()/'token.bin').read_bytes(),decrypt=True).decode()

def task_xml(exe):
 user=os.environ.get('USERDOMAIN','.')+'\\'+os.environ.get('USERNAME','')
 start=dt.date.today().isoformat()+'T'+RUN_TIME+':00'
 return f'''<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.4" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
 <RegistrationInfo><Description>Collects official supermarket price files for ISNET once a day.</Description></RegistrationInfo>
 <Triggers>
  <CalendarTrigger><StartBoundary>{start}</StartBoundary><Enabled>true</Enabled><ScheduleByDay><DaysInterval>1</DaysInterval></ScheduleByDay></CalendarTrigger>
  <BootTrigger><Enabled>true</Enabled><Delay>PT10M</Delay></BootTrigger>
 </Triggers>
 <Principals><Principal id="Author"><UserId>{user}</UserId><LogonType>S4U</LogonType><RunLevel>LeastPrivilege</RunLevel></Principal></Principals>
 <Settings>
  <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
  <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries><StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
  <StartWhenAvailable>true</StartWhenAvailable><RunOnlyIfNetworkAvailable>true</RunOnlyIfNetworkAvailable>
  <WakeToRun>true</WakeToRun><ExecutionTimeLimit>PT2H</ExecutionTimeLimit>
  <RestartOnFailure><Interval>PT20M</Interval><Count>3</Count></RestartOnFailure>
  <IdleSettings><StopOnIdleEnd>false</StopOnIdleEnd><RestartOnIdle>false</RestartOnIdle></IdleSettings>
  <Enabled>true</Enabled>
 </Settings>
 <Actions Context="Author"><Exec><Command>"{exe}"</Command><Arguments>--run</Arguments></Exec></Actions>
</Task>'''

def elevated(exe,params):
 """Run one command elevated (Windows asks the user to approve) and return its exit code."""
 class SEI(ctypes.Structure):
  _fields_=[('cbSize',ctypes.c_ulong),('fMask',ctypes.c_ulong),('hwnd',ctypes.c_void_p),('lpVerb',ctypes.c_wchar_p),('lpFile',ctypes.c_wchar_p),
   ('lpParameters',ctypes.c_wchar_p),('lpDirectory',ctypes.c_wchar_p),('nShow',ctypes.c_int),('hInstApp',ctypes.c_void_p),('lpIDList',ctypes.c_void_p),
   ('lpClass',ctypes.c_wchar_p),('hkeyClass',ctypes.c_void_p),('dwHotKey',ctypes.c_ulong),('hIcon',ctypes.c_void_p),('hProcess',ctypes.c_void_p)]
 sei=SEI();sei.cbSize=ctypes.sizeof(SEI);sei.fMask=0x40;sei.lpVerb='runas';sei.lpFile=exe;sei.lpParameters=params;sei.nShow=0
 ctypes.windll.shell32.ShellExecuteExW.argtypes=[ctypes.POINTER(SEI)]
 if not ctypes.windll.shell32.ShellExecuteExW(ctypes.byref(sei)):return None
 k=ctypes.windll.kernel32
 k.WaitForSingleObject.argtypes=[ctypes.c_void_p,ctypes.c_ulong];k.GetExitCodeProcess.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_ulong)];k.CloseHandle.argtypes=[ctypes.c_void_p]
 k.WaitForSingleObject(sei.hProcess,120000)
 code=ctypes.c_ulong();k.GetExitCodeProcess(sei.hProcess,ctypes.byref(code));k.CloseHandle(sei.hProcess)
 return code.value

def register_task(exe):
 xml=home()/'task.xml';xml.write_text(task_xml(exe),encoding='utf-16')
 user=os.environ.get('USERDOMAIN','.')+'\\'+os.environ.get('USERNAME','')
 schtasks=str(Path(os.environ.get('SystemRoot','C:\\Windows'))/'System32'/'schtasks.exe')
 return elevated(schtasks,f'/Create /TN "{TASK}" /XML "{xml}" /RU "{user}" /NP /F')

def task_exists():
 r=subprocess.run(['schtasks','/Query','/TN',TASK],capture_output=True,creationflags=0x08000000)
 return r.returncode==0

# ---------- collection ----------
class Log:
 def __init__(self,ui=None):
  (home()/'logs').mkdir(parents=True,exist_ok=True);self.path=home()/'logs'/(now().strftime('%Y%m%d')+'.log');self.ui=ui
 def __call__(self,msg):
  line=now().strftime('%H:%M:%S')+' '+msg
  with self.path.open('a',encoding='utf-8') as f:f.write(line+'\n')
  if self.ui:self.ui(line)

def registry(log):
 import requests
 try:
  r=requests.get(REGISTRY_URL,timeout=30)
  if r.status_code==200:
   reg=validate_registry(r.json());log(f"registry: {reg['branch_count'] if 'branch_count' in reg else len(reg['branches'])} branches (current, from GitHub)");return reg
 except Exception as ex:log('registry download failed: '+type(ex).__name__)
 reg=json.loads((BUNDLE/'scripts/super-central/registry.json').read_text(encoding='utf-8'));validate_registry(reg)
 log(f"registry: {len(reg['branches'])} branches (built in)");return reg

def cleanup():
 limit=now().date()-dt.timedelta(days=CACHE_DAYS)
 for d in (home()/'cache').glob('*'):
  try:
   if dt.datetime.strptime(d.name,'%Y%m%d').date()<limit:shutil.rmtree(d,ignore_errors=True)
  except ValueError:pass
 for f in (home()/'logs').glob('*.log'):
  if f.stat().st_mtime<time.time()-LOG_DAYS*86400:f.unlink(missing_ok=True)
 for f in (home()/'work').glob('*'):
  if f.is_dir():shutil.rmtree(f,ignore_errors=True)
  else:f.unlink(missing_ok=True)

def collect_and_upload(log,cities=None,label='all'):
 t=now();stamp=t.strftime('%Y%m%d-%H%M');work=home()/'work'/stamp;work.mkdir(parents=True,exist_ok=True)
 reg=registry(log)
 m=cc.collect(reg,work/'out',home()/'cache'/t.strftime('%Y%m%d'),cities=cities,now=t,log=log)
 for city,s in m['cities'].items():log(f"{city}: {s['collected']} of {s['branches']} branches collected")
 for chain,s in m['chains'].items():
  if s['status']!='ok':log(f"chain problem: {chain} {s['collected']}/{s['branches']} {list(s['errors'])}")
 zp=work/f'bundle-{stamp}-{label}.zip';cc.pack(work/'out',zp);log(f'bundle {zp.stat().st_size//1024} KB')
 latest=Intake(load_token()).publish(zp,m);log('uploaded '+latest['bundle'])
 state={'last_success':t.isoformat(),'bundle':latest['bundle'],'cities':m['cities'],'chains':latest['chains']}
 (home()/'state.json').write_text(json.dumps(state,ensure_ascii=False,indent=1),encoding='utf-8')
 return m

def scheduled_run():
 home().mkdir(parents=True,exist_ok=True);log=Log()
 lock=home()/'run.lock'
 try:fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
 except FileExistsError:
  if time.time()-lock.stat().st_mtime<3*3600:log('another run is active');return 0
  lock.unlink();fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
 try:
  state=json.loads((home()/'state.json').read_text(encoding='utf-8')) if (home()/'state.json').exists() else {}
  if state.get('last_success','')[:10]==now().date().isoformat():log('already collected today');return 0
  if now().hour<6:log('too early; official files are published overnight');return 0
  collect_and_upload(log);cleanup();return 0
 except Exception:
  log('FAILED '+traceback.format_exc(limit=3).replace('\n',' | '));return 2
 finally:
  os.close(fd);lock.unlink(missing_ok=True)

# ---------- origin check ----------
SOURCE_REPO='isnet-media/isnet-real-estate-site';BUILD_WORKFLOW='.github/workflows/super-central-build.yml'
def verify_origin(path):
 """Look up this exact file (by SHA-256) in GitHub's build-provenance records of the
 sites repository. Returns (ok, sha256, detail). Run before anything is installed."""
 import base64,hashlib,requests
 digest=hashlib.sha256(Path(path).read_bytes()).hexdigest()
 try:r=requests.get(f'https://api.github.com/repos/{SOURCE_REPO}/attestations/sha256:{digest}',headers={'Accept':'application/vnd.github+json'},timeout=30)
 except Exception as ex:return False,digest,'GitHub לא זמין: '+type(ex).__name__
 if r.status_code!=200:return False,digest,'לא נמצא רישום בנייה של GitHub לקובץ הזה'
 for att in r.json().get('attestations',[]):
  try:
   st=json.loads(base64.b64decode(att['bundle']['dsseEnvelope']['payload']))
   wf=st['predicate']['buildDefinition']['externalParameters']['workflow']
   if any(x['digest'].get('sha256')==digest for x in st['subject']) and wf['repository']=='https://github.com/'+SOURCE_REPO and wf['path']==BUILD_WORKFLOW:
    return True,digest,'נבנה ב-GitHub מ-'+SOURCE_REPO+' ('+wf.get('ref','')+')'
  except (KeyError,ValueError,TypeError):continue
 return False,digest,'רישום הבנייה לא תואם למאגר ולתהליך הצפויים'

# ---------- installer UI ----------
def ask_token():
 import tkinter as tk
 result={}
 root=tk.Tk();root.title(APP_NAME+' - GitHub token');root.attributes('-topmost',True);root.resizable(False,False)
 tk.Label(root,text='Paste the token that GitHub showed you (starts with github_pat_):',padx=12,pady=8).pack()
 e=tk.Entry(root,show='*',width=70);e.pack(padx=12);e.focus_set()
 def ok(*_):result['t']=e.get().strip();root.destroy()
 tk.Button(root,text='OK',width=12,command=ok).pack(pady=10);root.bind('<Return>',ok)
 root.mainloop();return result.get('t','')

class Progress:
 def __init__(self):
  import tkinter as tk
  self.tk=tk;self.root=tk.Tk();self.root.title(APP_NAME+' - first run');self.root.geometry('760x420')
  self.text=tk.Text(self.root,font=('Consolas',9));self.text.pack(fill='both',expand=True)
  self.lines=[];self.lock=threading.Lock();self.done=False;self.root.after(300,self.flush)
 def add(self,line):
  with self.lock:self.lines.append(line)
 def flush(self):
  with self.lock:lines,self.lines=self.lines,[]
  for l in lines:self.text.insert('end',l+'\n');self.text.see('end')
  if self.done and not lines:self.root.destroy();return
  self.root.after(300,self.flush)
 def run(self,work):
  result={}
  def target():
   try:result['value']=work(self.add)
   except Exception as ex:result['error']=ex;self.add('ERROR '+''.join(traceback.format_exception_only(ex)).strip())
   finally:time.sleep(2);self.done=True
  threading.Thread(target=target,daemon=True).start();self.root.mainloop()
  if 'error' in result:raise result['error']
  return result['value']

def summary(m):
 lines=[f"{c}: {s['collected']}/{s['branches']}" for c,s in m['cities'].items()]
 bad=[f"{ch}: {', '.join(s['errors']) or s['status']}" for ch,s in m['chains'].items() if s['status']!='ok']
 return '\n'.join(lines),'\n'.join(bad)

def install():
 if getattr(sys,'frozen',False):
  ok,digest,detail=verify_origin(sys.executable)
  if not ok:
   box('הקובץ לא אומת ולכן לא הותקן דבר.\n\n'+detail+'\nSHA-256: '+digest+'\n\nהורד אותו מחדש רק מדף GitHub של isnet-real-estate-site.',MB_OK|MB_ICONERR);return 4
  Log()('origin verified '+digest+' '+detail)
 if box('ההתקנה תעשה את הדברים הבאים:\n\n1. תוודא שקיים מאגר הקליטה isnet-super-intake ב-GitHub.\n2. תבקש ממך פעם אחת אסימון GitHub שמוגבל למאגר הזה בלבד.\n3. תריץ ניסוי: אשדוד, ואחריה שש הערים האחרות.\n4. תגדיר משימה יומית ב-Windows (יופיע אישור מנהל).\n\nהאתרים החיים לא משתנים. להמשיך?'+('\n\nמקור הקובץ אומת מול GitHub.' if getattr(sys,'frozen',False) else ''),MB_OKCANCEL|MB_ICONINFO)!=1:return 1
 home().mkdir(parents=True,exist_ok=True)
 exe=home()/'isnet-super-collector.exe'
 if Path(sys.executable).resolve()!=exe.resolve():shutil.copy2(sys.executable,exe)
 intake=Intake()
 while not intake.repo_exists():
  webbrowser.open(REPO_PAGE)
  if box('צריך ליצור פעם אחת את מאגר הקליטה הציבורי isnet-super-intake.\n\nבדפדפן נפתח דף יצירת מאגר עם הפרטים כבר ממולאים. לחץ שם על "Create repository", ואז חזור לכאן ולחץ OK.',MB_OKCANCEL|MB_ICONINFO)!=1:return 1
 token=''
 if (home()/'token.bin').exists():
  try:token=load_token()
  except OSError:token=''
 while True:
  if token:
   try:
    if Intake(token).can_write():break
    box('האסימון תקין, אבל אין לו הרשאת כתיבה ל-isnet-super-intake. צריך לבחור את המאגר הזה ואת ההרשאה Contents: Read and write.',MB_OK|MB_ICONWARN)
   except Exception:box('GitHub לא קיבל את האסימון. נסה שוב.',MB_OK|MB_ICONWARN)
  webbrowser.open(TOKEN_PAGE)
  if box('בדפדפן נפתח דף יצירת אסימון ב-GitHub, עם השם, התוקף וההרשאה כבר ממולאים.\n\n1. בחר Repository access: Only select repositories, ובחר רק isnet-super-intake.\n2. לחץ Generate token והעתק אותו.\n3. לחץ כאן OK והדבק אותו בחלון הבא.\n\nהאסימון נשמר מוצפן במחשב הזה בלבד ולא נשלח לשום מקום אחר.',MB_OKCANCEL|MB_ICONINFO)!=1:return 1
  token=ask_token()
  if not token:continue
  save_token(token)
 ui=Progress();log_ui=lambda: Log(ui.add)
 def trial(_add):
  log=log_ui();log('trial 1: Ashdod only')
  a=collect_and_upload(log,cities=['ASHDOD'],label='ashdod-trial')
  s=a['cities']['ASHDOD']
  if s['collected']==0:raise RuntimeError('Ashdod trial collected no branches; stopping before the other cities')
  log('trial 2: all cities (files already downloaded are reused)')
  return a,collect_and_upload(log,label='all')
 try:ashdod,full=ui.run(trial)
 except Exception as ex:
  box('הניסוי נעצר ולא הוגדרה משימה יומית.\n\nסיבה: '+str(ex)[:300]+'\n\nהיומן נמצא ב:\n'+str(home()/'logs'),MB_OK|MB_ICONERR);return 2
 code=register_task(str(exe))
 if code!=0:
  box('האיסוף הצליח, אבל המשימה היומית לא הוגדרה (אישור המנהל בוטל או נכשל). אפשר להריץ שוב את הקובץ כדי לנסות שוב.',MB_OK|MB_ICONWARN);return 3
 cities,bad=summary(full)
 box('ההתקנה הסתיימה.\n\nסניפים שנאספו בניסוי:\n'+cities+('\n\nרשתות עם בעיה (הנתונים הקודמים שלהן נשמרים):\n'+bad if bad else '')+
  f'\n\nהאיסוף ירוץ כל יום ב-{RUN_TIME}, ויתחיל מיד כשהמחשב נדלק אם הוא היה כבוי. האתרים החיים לא השתנו.',MB_OK|MB_ICONINFO)
 return 0

def status():
 p=home()/'state.json'
 if not p.exists():box('עדיין אין איסוף שהסתיים בהצלחה.',MB_OK|MB_ICONINFO);return 0
 s=json.loads(p.read_text(encoding='utf-8'))
 box('איסוף אחרון שהצליח: '+s['last_success'][:16].replace('T',' ')+'\n\n'+'\n'.join(f"{c}: {v['collected']}/{v['branches']}" for c,v in s['cities'].items())+
  ('\n\nמשימה יומית: פעילה' if task_exists() else '\n\nמשימה יומית: לא מוגדרת'),MB_OK|MB_ICONINFO);return 0

def uninstall():
 if box('להסיר את המשימה היומית ואת הקבצים המקומיים של האוסף?',MB_YESNO|MB_ICONWARN)!=6:return 1
 schtasks=str(Path(os.environ.get('SystemRoot','C:\\Windows'))/'System32'/'schtasks.exe')
 if task_exists():elevated(schtasks,f'/Delete /TN "{TASK}" /F')
 for name in ('token.bin','state.json','task.xml'):(home()/name).unlink(missing_ok=True)
 shutil.rmtree(home()/'cache',ignore_errors=True);shutil.rmtree(home()/'work',ignore_errors=True)
 box('הוסר. האסימון ב-GitHub עדיין קיים; אפשר למחוק אותו בהגדרות GitHub.',MB_OK|MB_ICONINFO);return 0

def selftest(out):
 lines=[]
 reg=json.loads((BUNDLE/'scripts/super-central/registry.json').read_text(encoding='utf-8'));validate_registry(reg);lines.append(f"registry {len(reg['branches'])}")
 src=cc.Sources();lines.append('sources '+','.join(sorted(src.by_city)))
 lines.append('israel time '+now().isoformat())
 assert '<LogonType>S4U</LogonType>' in task_xml('C:\\x.exe') and '<WakeToRun>true</WakeToRun>' in task_xml('C:\\x.exe')
 if os.name=='nt':assert protect(protect(b'secret'),decrypt=True)==b'secret';lines.append('dpapi ok')
 import bs4,requests
 if os.name=='nt':import tkinter;lines.append('ui ok')
 Path(out).write_text('\n'.join(lines)+'\nSELFTEST OK\n',encoding='utf-8');return 0

def main(argv):
 if '--selftest' in argv:return selftest(argv[argv.index('--selftest')+1])
 if '--run' in argv:return scheduled_run()
 if '--status' in argv:return status()
 if '--uninstall' in argv:return uninstall()
 return install()

if __name__=='__main__':
 try:sys.exit(main(sys.argv[1:]))
 except SystemExit:raise
 except Exception as ex:
  try:Log()('CRASH '+traceback.format_exc(limit=5).replace('\n',' | '))
  except Exception:pass
  box('שגיאה לא צפויה: '+str(ex)[:300],MB_OK|MB_ICONERR);sys.exit(9)
