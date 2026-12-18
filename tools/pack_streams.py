"""Package the verified private Windows candidate. Never sweep a playtest folder."""
from pathlib import Path
import hashlib, sys, shutil, wave, zipfile, re
base=Path.cwd()
case=base/'playtests'/sys.argv[1]
target=base/'delivery-streams'
target.mkdir(exist_ok=True)
prefix='Tribalist-0.4.0-Streams-'
def h(data): return hashlib.sha256(data).hexdigest().upper()
def sha(path):return h(path.read_bytes())
def require(cond, note):
    if not cond: raise RuntimeError(note)
exe=case/'Tribalist.exe'
require(sha(base/'delivery/Tribalist-0.4.0-Windows-x64.zip')=='3465D6177CCC2EC1C9D70E7D86BC01BA20C181F8390B52460ABAD6BD1BA5B31D','original Canopy package drift')
require(sha(exe)==sys.argv[2],'binary mismatch')
require(sha(base/'b/EmxStandalone_artefacts/Release/Tribalist.exe')==sha(exe),'app drift')
logs=base/'docs/logs'
for action in ['streamsFinal','weaveCT','weaveUI','weaveTheme','weaveWASAPI','weaveSound','weaveLegacy','weaveParity','weaveVisual','weaveStress','weaveTest','weaveRepeat']:
    log=sorted(logs.glob('*-'+action+'.log'))[-1]
    result=log.read_text(encoding='utf-8-sig')
    require(result.rstrip().endswith('Exit: 0'),action+' failed')
    if action in ('weaveUI','weaveWASAPI','weaveTheme'): require('Binary '+sha(exe) in result,'wrong tested binary')
    for sig,name in re.findall(r'^([0-9A-F]{64})  (.+)$',result,re.M):
        if name.startswith(('core\\','app\\','tests\\')) or name in ('CMakeLists.txt','run.ps1'):
            require(sha(base/name)==sig,'source changed '+name)
require('Failed 0' in (case/'checks/checks.txt').read_text(encoding='utf8'),'interface checks')
old=base.parent/'VTM/playtests/20261218-menu-b'
require(sha(old/'CANDIDATE.sha256')=='044369BF750770B8B170F855486017E5A172D36F54967A5E452DBBC5D20FA875','legacy pin')
require(sha(base.parent/'VTWeb/player/dist/index.html')=='BFFD5544C9D32087F6E188BD9940541C7312CBB723086B9CB360E109A2F449AB','web pin')
legacy=list((old/'Audio').glob('*.wav'))
require(len(legacy)==8,'missing references')
for p in legacy:
    require(sha(case/'Audio'/p.name)==sha(p),p.name+' changed')
    print('MATCH 0.3.1',p.name,sha(p))
guide=base/'docs/Start-here.txt'
tour=case/'Listening'/'Tribalist-Streams.wav'
demo=[tour]+[case/'Listening'/f'Forest-{seed}.wav' for seed in [23,91]]+[case/'Listening'/'Manual.wav']
require(len(set(map(sha,demo)))==4,'duplicate render')
for i,p in enumerate(demo):
    with wave.open(str(p)) as f:
        require(f.getparams()[:4]==(2,3,48000,921600 if i==3 else 2457600),'bad wave length')
    print('MATCH device audio',p.name,sha(p))
    require(sha(p)==sha(case/'Repeat'/p.name),'render not reproducible')
notices={p.relative_to(base).as_posix():p for p in (base/'notices').glob('*') if p.is_file()}
app={'Tribalist.exe':exe,'Start-here.txt':guide,'Rainforest.emxstudy':case/'checks/Rainforest.emxstudy',
    'Tribalist-Streams.png':case/'theme/Playing.png',**notices,**{'Listening/'+p.name:p for p in demo}}
require(app['Rainforest.emxstudy'].stat().st_size==10600,'preset must have no embedded audio')
src={p.relative_to(base).as_posix():p for folder in ['core','app','tests','reference','notices']
     for p in (base/folder).rglob('*') if p.is_file()}
for name in ['CMakeLists.txt','run.ps1','README.md','docs/Start-here.txt','tools/verify_theme.py','tools/parity.py','tools/verify_audio.py','tools/qa-report.py','tools/measure_kick.py']:
    src[name]=base/name
for files in (app,src):
    require(not any(any(x in f.lower() for x in ('private-voice','speechfixture','hl2','breencast','/checks/')) for f in files),'private input in delivery')
def manifest(files):return ''.join(sha(p)+'  '+name+'\n' for name,p in sorted(files.items()))
pin=manifest({**{'source/'+k:v for k,v in src.items()},**{'app/'+k:v for k,v in app.items()}})
(case/'CANDIDATE.sha256').write_bytes(pin.encode('utf8'))
print('CANDIDATE',sha(case/'CANDIDATE.sha256'))
def package(label,files):
    path=target/(prefix+label+'.zip')
    folder=path.stem+'/'
    with zipfile.ZipFile(path,'x',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for name,p in sorted(files.items()):z.write(p,folder+name)
        z.writestr(folder+'SHA256.txt',manifest(files))
    with zipfile.ZipFile(path) as z:
        require(z.testzip() is None,'bad CRC')
        require(len(z.namelist())==len(files)+1,'bad inventory')
        for name,p in files.items():require(h(z.read(folder+name))==sha(p),'archive error '+name)
        print('VERIFIED',path.name,len(files)+1,'entries',path.stat().st_size,sha(path))
package('Windows-x64',app)
package('Source',src)
shutil.copyfile(tour,target/tour.name)
print('LISTENING',tour.name,sha(tour))
shutil.copyfile(case/'theme/Playing.png',target/'Tribalist-Streams.png')
print('PREVIEW',sha(target/'Tribalist-Streams.png'))

