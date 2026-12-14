"""Focused actual checker lint tests; source definitions only, no top-level build/model validation."""
from pathlib import Path
import ast,json,re,tempfile,unittest
H=Path(__file__).resolve().parent
C=H/'check_consistency.py'
tree=ast.parse(C.read_text(encoding='utf-8-sig'))
nodes=[n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))]
ns={'re':re,'Path':Path,'problem':lambda message:None}
exec(compile(ast.Module(body=nodes,type_ignores=[]),str(C),'exec'),ns)
N=json.loads((H/'papyrus_natives.json').read_text(encoding='utf-8'))['natives']
class Catalog155(unittest.TestCase):
 def lint(self,body):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'Probe.psc';p.write_text('Scriptname Probe extends Quest\nActor Property a Auto\nQuest Property q Auto\nTopic Property t Auto\nFunction Run()\n'+body+'\nEndFunction\n')
   s=ns['Script'](p);out=[];ns['lint_source'](s,{s.name:s},N,out.append);return out
 def test_valid_required_optional_arity(self):
  self.assertEqual(self.lint('a.GetRace()\nq.SetActive()\nq.SetActive(true)\nq.IsActive()\na.Say(t)\na.Say(t,None,false,a)'),[])
 def test_wrong_arity_each_native(self):
  for call in ['a.GetRace(1)','q.SetActive(true,false)','q.IsActive(true)','a.Say()','a.Say(t,None,false,a,1)']:
   with self.subTest(call=call):
    errors=self.lint(call);self.assertEqual(len(errors),1);self.assertIn('argument(s)',errors[0])
 def test_unknown_call_still_rejected(self):
  errors=self.lint('a.NotAKnownNative155()');self.assertEqual(len(errors),1);self.assertIn('NotAKnownNative155',errors[0])
if __name__=='__main__':unittest.main(verbosity=2)
