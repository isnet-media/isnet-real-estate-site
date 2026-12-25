"""Fetch the newest collector bundle and raise or clear one GitHub issue. No AI involved.

  fetch  --dest DIR           download latest bundle, verify hash and age, unzip
  alert  --results DIR        compare with processing results; open/update/close the issue

The issue is the alert: GitHub emails the repository watchers when it opens and
when its content changes. It is closed automatically when everything is fine.
"""
from pathlib import Path
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
import argparse,json,os,subprocess,sys,zipfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
from super_central_intake import Intake

TZ=ZoneInfo('Asia/Jerusalem');SILENT_HOURS=30
TITLE='סופר: התראת איסוף מחירים מרכזי';LABEL='super-collector'

def fetch(dest):
 dest=Path(dest);dest.mkdir(parents=True,exist_ok=True)
 token=os.environ.get('GITHUB_TOKEN');it=Intake(token)
 def ready(v):
  if os.environ.get('GITHUB_OUTPUT'):
   with open(os.environ['GITHUB_OUTPUT'],'a') as f:f.write(f'ready={v}\n')
 if not it.repo_exists() or it.call('GET',f'/repos/{it.repo}/releases/tags/bundles',ok=(200,404)).status_code==404:
  print('setup pending: no collector bundle yet');ready('false');return
 latest=it.download(dest/'bundle.zip')
 zipfile.ZipFile(dest/'bundle.zip').extractall(dest/'bundle');(dest/'bundle.zip').unlink()
 (dest/'latest.json').write_text(json.dumps(latest,ensure_ascii=False,indent=1),encoding='utf-8')
 print('bundle',latest['bundle'],'collected',latest['collected_at']);ready('true')

def problems(latest,results,now):
 out=[]
 if latest is None:return ['לא נמצא אף איסוף במאגר הקליטה.']
 age=now-datetime.fromisoformat(latest['collected_at'])
 if age>timedelta(hours=SILENT_HOURS):out.append(f"המחשב האוסף לא שלח נתונים מאז {latest['collected_at'][:16].replace('T',' ')} (יותר מ-{SILENT_HOURS} שעות). כנראה שהמחשב כבוי, מנותק או שהמשימה נכשלה.")
 for chain,s in sorted(latest['chains'].items()):
  if s['status']!='ok':out.append(f"{chain}: נאספו {s['collected']} מתוך {s['branches']} סניפים. {'; '.join(s['errors'])}. הנתונים הקודמים של הסניפים האלה נשמרים.")
 for city,r in sorted(results.items()):
  if r.get('status')!='ok':out.append(f"{city}: עיבוד הנתונים נכשל ({r.get('step','')}). האתר לא מושפע.")
 return out

def gh(*args):return subprocess.run(['gh',*args],check=True,text=True,capture_output=True).stdout

def alert(results_dir,latest_path):
 now=datetime.now(TZ)
 latest=json.loads(Path(latest_path).read_text(encoding='utf-8')) if latest_path and Path(latest_path).exists() else None
 if latest is None:
  it=Intake(os.environ.get('GITHUB_TOKEN'))
  if not it.repo_exists():print('setup pending: intake repository not created yet; no alert');return
  try:latest,_=it.latest()
  except Exception:latest=None
 results={}
 for f in Path(results_dir).glob('*/result.json') if results_dir and Path(results_dir).exists() else []:
  r=json.loads(f.read_text(encoding='utf-8'));results[r['city']]=r
 found=problems(latest,results,now)
 body_lines=['מצב בבדיקה האוטומטית של '+now.strftime('%d.%m.%Y %H:%M')+':','']+['- '+p for p in found]
 if latest:body_lines+=['','איסוף אחרון: '+latest['collected_at'][:16].replace('T',' '),'']+[f"- {c}: {s['collected']}/{s['branches']}" for c,s in latest['cities'].items()]
 body='\n'.join(body_lines)
 issues=json.loads(gh('issue','list','--label',LABEL,'--state','open','--json','number,body'))
 if found:
  if not issues:
   subprocess.run(['gh','label','create',LABEL,'--color','B60205','--force'],capture_output=True)
   gh('issue','create','--title',TITLE,'--label',LABEL,'--body',body)
  elif issues[0]['body'].split('\n',2)[-1]!=body.split('\n',2)[-1]:
   gh('issue','comment',str(issues[0]['number']),'--body',body);gh('issue','edit',str(issues[0]['number']),'--body',body)
 else:
  for i in issues:gh('issue','close',str(i['number']),'--comment','הכול תקין שוב: '+now.strftime('%d.%m.%Y %H:%M'))
 print('\n'.join(found) or 'no problems')

if __name__=='__main__':
 p=argparse.ArgumentParser();sub=p.add_subparsers(dest='cmd',required=True)
 f=sub.add_parser('fetch');f.add_argument('--dest',required=True)
 a=sub.add_parser('alert');a.add_argument('--results');a.add_argument('--latest')
 x=p.parse_args()
 fetch(x.dest) if x.cmd=='fetch' else alert(x.results,x.latest)
