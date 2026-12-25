"""Upload collector bundles to the public intake repository and read them back.

The collector's token is a fine-grained token for the intake repository only
(Contents: read and write). It never has access to the sites repository.
Bundles are release assets, not git commits, so they do not grow any git
history. Only the newest KEEP bundles are kept.
"""
import hashlib,json,time
from pathlib import Path
import requests

INTAKE='isnet-media/isnet-super-intake'
TAG='bundles'
KEEP=7
API='https://api.github.com'

class Intake:
 def __init__(self,token=None,repo=INTAKE,session=None):
  self.repo=repo;self.s=session or requests.Session()
  self.s.headers.update({'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','User-Agent':'isnet-super-collector'})
  if token:self.s.headers['Authorization']='Bearer '+token
 def call(self,method,url,ok=(200,201,204),**kw):
  for attempt in range(4):
   try:
    r=self.s.request(method,url if url.startswith('https://') else API+url,timeout=(20,600),**kw)
   except (requests.ConnectionError,requests.Timeout):
    if attempt==3:raise
    time.sleep(5*(attempt+1));continue
   if r.status_code in (502,503,504) and attempt<3:time.sleep(5*(attempt+1));continue
   if r.status_code not in ok:raise RuntimeError(f'GitHub {method} {r.status_code}: {r.text[:200]}')
   return r
 def repo_exists(self):
  r=self.s.get(f'{API}/repos/{self.repo}',timeout=20)
  return r.status_code==200
 def can_write(self):
  r=self.call('GET',f'/repos/{self.repo}')
  return bool(r.json().get('permissions',{}).get('push'))
 def release(self):
  r=self.call('GET',f'/repos/{self.repo}/releases/tags/{TAG}',ok=(200,404))
  if r.status_code==200:return r.json()
  # An empty repository has no commit to tag; create a README first.
  readme=self.call('GET',f'/repos/{self.repo}/contents/README.md',ok=(200,404))
  if readme.status_code==404:
   import base64
   body='# ISNET supermarket price intake\n\nOfficial price files collected in Israel by the ISNET collector.\nRelease assets only; processed by isnet-media/isnet-real-estate-site.\n'
   self.call('PUT',f'/repos/{self.repo}/contents/README.md',json={'message':'Create intake repository','content':base64.b64encode(body.encode()).decode()})
  return self.call('POST',f'/repos/{self.repo}/releases',json={'tag_name':TAG,'name':'Collector bundles','body':'Daily bundles from the ISNET supermarket collector. Newest 7 are kept.'}).json()
 def upload(self,release,path,name,content_type):
  for a in release.get('assets',[]):
   if a['name']==name:self.call('DELETE',f"/repos/{self.repo}/releases/assets/{a['id']}")
  url=release['upload_url'].split('{')[0]
  data=Path(path).read_bytes()
  return self.call('POST',url,params={'name':name},data=data,headers={'Content-Type':content_type}).json()
 def publish(self,zip_path,manifest):
  """Upload one bundle and then latest.json pointing at it. Returns latest.json."""
  release=self.release();name=Path(zip_path).name
  digest=hashlib.sha256(Path(zip_path).read_bytes()).hexdigest()
  asset=self.upload(release,zip_path,name,'application/zip')
  if asset.get('size')!=Path(zip_path).stat().st_size:raise RuntimeError('Upload size mismatch')
  latest={'schema':1,'bundle':name,'sha256':digest,'size':asset['size'],'collected_at':manifest['collected_at'],'finished_at':manifest['finished_at'],
   'collector_version':manifest['collector_version'],'cities':manifest['cities'],'chains':{k:{'status':v['status'],'collected':v['collected'],'branches':v['branches'],'errors':v['errors']} for k,v in manifest['chains'].items()}}
  tmp=Path(zip_path).with_name('latest.json');tmp.write_text(json.dumps(latest,ensure_ascii=False,indent=1),encoding='utf-8')
  self.upload(self.release(),tmp,'latest.json','application/json')
  self.rotate()
  return latest
 def rotate(self):
  assets=[a for a in self.release().get('assets',[]) if a['name'].startswith('bundle-') and a['name'].endswith('.zip')]
  for a in sorted(assets,key=lambda a:a['name'],reverse=True)[KEEP:]:self.call('DELETE',f"/repos/{self.repo}/releases/assets/{a['id']}")
 def latest(self):
  rel=self.call('GET',f'/repos/{self.repo}/releases/tags/{TAG}').json()
  assets={a['name']:a for a in rel['assets']}
  latest=self.s.get(assets['latest.json']['browser_download_url'],timeout=60).json()
  return latest,assets
 def download(self,dest):
  """Download the newest bundle and verify it against latest.json."""
  latest,assets=self.latest();a=assets[latest['bundle']]
  r=self.s.get(a['browser_download_url'],timeout=(20,900));r.raise_for_status()
  if hashlib.sha256(r.content).hexdigest()!=latest['sha256']:raise RuntimeError('Bundle hash does not match latest.json')
  Path(dest).write_bytes(r.content);return latest
