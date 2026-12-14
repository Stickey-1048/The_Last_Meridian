"""Actual extracted185 helper in existing interpreter; lookup explicitly stubbed. Not native evidence."""
from pathlib import Path
import sys,json,tempfile,unittest
H=Path(__file__).resolve().parent;W=H.parents[1]
sys.path.insert(0,str(W/'tools/papyrus_sim'))
import sim
s=(W/'scripts/Source/User/TLM/Act1Walk.psc').read_text(encoding='utf-8');start=s.index('Function ResolveMissingPikeVoice185(');actual=s[start:s.index('EndFunction',start)+len('EndFunction')]
STUB='Scriptname Mini185 extends Quest\nVoiceType Property PikeRecordedVoice Auto Const\nReferenceAlias Property Alias_Pike Auto Const\nObjectReference Property OpeningOriginalPike Auto Const\n'
class Resolution195(unittest.TestCase):
 def case(self,returned='voice'):
  td=tempfile.TemporaryDirectory(prefix='tlm185-');self.addCleanup(td.cleanup);f=Path(td.name);(f/'Mini185.psc').write_text(STUB+actual,encoding='utf-8');(f/'p.json').write_text(json.dumps({'Records':[],'Messages':[],'Quests':[{'EditorId':'Q185','Flags':[],'Stages':[],'Objectives':[],'Aliases':[],'Scripts':[{'Name':'Mini185','Props':[]}]}]}))
  sess=sim.Session(f,f/'p.json',None,W/'tools/papyrus_natives.json');inst=sess.quests['Q185'].scripts[0];pike=sim.Actor(sim.Form('OriginalAda','Npc',True));other=sim.Actor(sim.Form('WrongAda','Npc',True));voice=sim.VoiceType('OwnedAda894');previous=sim.VoiceType('PreviousVoice');pike.voice_override=previous
  alias=sim.Alias(sess.quests['Q185'],{'Id':19,'Name':'Pike','Flags':[]});alias.ref=pike;inst.props.update(alias_pike=alias,openingoriginalpike=pike,pikerecordedvoice=None);calls=[];overrides=[]
  # The repository catalog provides the exact SDK signature; lookup behavior alone is stubbed.
  value={'voice':voice,'none':None,'wrong':sim.Form('NotAVoice','Static')}[returned]
  def lookup(fid,filename):calls.append((fid,filename));return value
  sess.g_game_getformfromfile=lookup
  original_set=sess.n_actor_setoverridevoicetype
  def override(actor,context,v):overrides.append((actor,v));return original_set(actor,context,v)
  sess.n_actor_setoverridevoicetype=override
  return sess,inst,pike,other,alias,voice,previous,calls,overrides
 def runhelper(self,c,actor=None):
  c[0].invoke('Q185','ResolveMissingPikeVoice185',[c[2]if actor is None else actor])
 def test_valid_missing_binding_resolves_only_exact_owned_identity(self):
  c=self.case();self.runhelper(c);self.assertEqual(c[7],[(0x894,'TLMCommonwealthOpening141.esp')]);self.assertEqual(c[8],[(c[2],c[5])]);self.assertIs(c[2].voice_override,c[5])
 def test_absent_addon_or_wrong_type_preserves_previous_voice(self):
  for value in ['none','wrong']:
   with self.subTest(value=value):
    c=self.case(value);self.runhelper(c);self.assertEqual(c[8],[]);self.assertIs(c[2].voice_override,c[6])
 def test_bound_property_never_uses_fallback(self):
  c=self.case();c[1].props['pikerecordedvoice']=c[5];self.runhelper(c);self.assertEqual(c[7],[]);self.assertEqual(c[8],[])
 def test_wrong_original_actor_never_looked_up(self):
  c=self.case();self.runhelper(c,c[3]);self.assertEqual(c[7],[]);self.assertEqual(c[8],[])
 def test_wrong_alias_never_looked_up(self):
  c=self.case();c[4].ref=c[3];self.runhelper(c);self.assertEqual(c[7],[]);self.assertEqual(c[8],[])
 def test_dead_original_refuses(self):
  c=self.case();c[2].dead=True;self.runhelper(c);self.assertEqual(c[7],[]);self.assertEqual(c[8],[])
 def test_living_pre_enable_disabled_original_resolves_without_enabling(self):
  c=self.case();c[2].disabled=True;self.runhelper(c);self.assertEqual(c[7],[(0x894,'TLMCommonwealthOpening141.esp')]);self.assertEqual(c[8],[(c[2],c[5])]);self.assertTrue(c[2].disabled)
 def test_alias_changed_during_lookup_never_overridden(self):
  c=self.case();lookup=c[0].g_game_getformfromfile
  def changed(fid,name):v=lookup(fid,name);c[4].ref=c[3];return v
  c[0].g_game_getformfromfile=changed;self.runhelper(c);self.assertEqual(c[8],[]);self.assertIs(c[2].voice_override,c[6])
 def test_binding_filled_during_lookup_defers_to_bound_path(self):
  c=self.case();lookup=c[0].g_game_getformfromfile
  def changed(fid,name):v=lookup(fid,name);c[1].props['pikerecordedvoice']=c[5];return v
  c[0].g_game_getformfromfile=changed;self.runhelper(c);self.assertEqual(c[8],[])
if __name__=='__main__':unittest.main(verbosity=2)
