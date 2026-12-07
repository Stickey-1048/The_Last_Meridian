"""Exact producer inputs for three recorded scenario-12 runs; no current-fixture edits."""
import hashlib,io,json,subprocess,tempfile,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
PRODUCER='3b28aaee8fea57822820ab179ab16cfe38a0f764'
RECORDED={'3b28aae':PRODUCER,'9713676':'97136764415ac67d13268be61bea620169b20250'}
TREES={'tools/PluginBuilder':'f182dd450acde123fcec6b1b4940f6e798d7b862','tools/StandInMaster':'5694d226c3bb2e4fb6715e5fd017b2e8cba276e6'}
_cache=None
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def git(*args):return subprocess.check_output(['git','-C',str(ROOT),*args])
def verify_producer(revision):
 for path,tree in TREES.items():
  if git('rev-parse',revision+':'+path).decode().strip()!=tree:raise AssertionError('Recorded fixture producer tree differs: '+path)
def scenario12_inputs(recorded_commit,current_plugin,current_vanilla):
 """Only named recorded runs select old inputs; current and all other replays retain theirs."""
 global _cache
 if recorded_commit not in RECORDED:return current_plugin,current_vanilla
 revision=RECORDED[recorded_commit]
 if git('rev-parse',recorded_commit+'^{commit}').decode().strip()!=revision:raise AssertionError('Recorded fixture commit differs')
 verify_producer(revision);verify_producer(PRODUCER)
 # Both actual recorded producer trees are identical; build their shared exact source once.
 if _cache is None:
  parent=ROOT/'build/recorded-fixtures301';parent.mkdir(parents=True,exist_ok=True)
  work=Path(tempfile.mkdtemp(prefix='scenario12-',dir=parent));source=work/'source';source.mkdir()
  archive=git('archive','--format=zip',PRODUCER,*TREES)
  with zipfile.ZipFile(io.BytesIO(archive))as z:
   for row in z.infolist():
    if row.is_dir():continue
    dest=source/row.filename
    if not dest.resolve().is_relative_to(source.resolve()):raise AssertionError('Producer archive path escaped')
    dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(z.read(row))
  source_pins={p.relative_to(source).as_posix():sha(p)for p in source.rglob('*')if p.is_file()}
  master=work/'Fallout4.esm';out=work/'fixture'
  for label,cmd in [('master',['dotnet','run','--project','tools/StandInMaster','--',str(master),'default']),('plugin',['dotnet','run','--project','tools/PluginBuilder','--','--out',str(out),'--fallout4-esm',str(master)])]:
   result=subprocess.run(cmd,cwd=source,capture_output=True,text=True);(work/(label+'.log')).write_text(result.stdout+result.stderr,encoding='utf-8')
   if result.returncode:raise AssertionError('Historical fixture producer failed: '+str(work/(label+'.log')))
  plugin=out/'TheLastMeridian.json';vanilla=out/'TheLastMeridian.vanilla.json'
  pins={str(p):sha(p)for p in [master,plugin,vanilla,*[source/n for n in source_pins]]}
  (work/'provenance.json').write_text(json.dumps({'producerCommit':PRODUCER,'recordedCommitSources':RECORDED,'producerTrees':TREES,'sourceFiles':source_pins,'generatedInputs':{str(p):pins[str(p)]for p in [master,plugin,vanilla]}},indent=2)+'\n',encoding='utf-8')
  _cache=(plugin,vanilla,pins)
 plugin,vanilla,pins=_cache
 for name,pin in pins.items():
  if sha(Path(name))!=pin:raise AssertionError('Frozen historical fixture/source changed: '+name)
 return plugin,vanilla
