"""Actual Person/controller fixture; Sound and native answer outcomes are explicit doubles."""
from pathlib import Path
import sys,tempfile,shutil,unittest
sys.dont_write_bytecode=True
import test_act1 as a
import sim
SOURCE=Path(__file__).resolve().parents[2]/'scripts/Source/User/TLM/Act1Walk.psc'
class Nell476(unittest.TestCase):
 def case(self,mode='take',choice=0,offer=0):
  td=tempfile.TemporaryDirectory(prefix='nell476-');self.addCleanup(td.cleanup);d=Path(td.name);shutil.copytree(a.SCRIPTS,d/'scripts');shutil.copyfile(SOURCE,d/'scripts/Act1Walk.psc')
  p=a.Person(self,coin=1,scripts=d/'scripts');p.to_the_ambush();p.press('Dunmore',{'DunmoreHold':['risk'],'DunmoreBreaks':[0]},['dunmore_speech_success']);s=p.s;o=s.quests['TLM_A1'].scripts[0];nell=s.placed[a.REF+'Nell'];other=s.placed[a.REF+'Abel'];listener=s.player
  o.props['nell savedsound'.replace(' ','')]=None if mode=='absent'else sim.Sound('SyntheticNellSound476');o.props['openingoriginalnell']=nell
  s.answers={a.MSG+'NellSaved':[choice],a.MSG+'NellWho':[0],a.MSG+'NellOffer':[offer]};s.walk_to(a.REF+'Nell');native=s.native;shown=[]
  def hook(gs,obj,ctx,name,args,frame,line):
   if name.lower()=='play'and getattr(obj,'editor_id',None)=='SyntheticNellSound476':
    if mode=='nohandle':return -1
    if mode=='latehandle':
     result=yield from native(gs,obj,ctx,name,args,frame,line);s.remote_event(listener,'OnPlayerLoadGame',[]);yield('sleep',.1);return result
   if name.lower()=='show'and getattr(obj,'editor_id',None)==a.MSG+'NellSaved':
    shown.append(name)
    if mode=='cancel':return -1
    if mode=='badanswer':return 99
    if mode=='combat':nell.combat_target=listener
    if mode=='actor':o.props['openingoriginalnell']=other
    if mode=='alias':o.props['alias_nell'].ref=other
    if mode=='player':
     replacement=sim.Actor(sim.Form('ReplacementPlayer476','ActorBase',True));replacement.cell=listener.cell;replacement.pos=listener.pos;s.player=replacement
    if mode=='load':s.remote_event(listener,'OnPlayerLoadGame',[]);yield('sleep',.1)
   return(yield from native(gs,obj,ctx,name,args,frame,line))
  s.native=hook;s.press_activate(a.REF+'Nell');s.run(s.now+3)
  self.assertFalse([l for l in s.papyrus_log if l.startswith('error:')]);return p,o,shown,nell
 def test_take_actor_bound_once(self):
  p,o,shown,nell=self.case();self.assertEqual(p.has(p.caps),30);self.assertTrue(o.vars['nellthanked']);instances=[v for v in p.s.sound_instances.values()if v['sound'].editor_id=='SyntheticNellSound476'];self.assertEqual(len(instances),1);self.assertIs(instances[0]['source'],nell)
  p.s.answers={a.MSG+'NellSavedAfter':[0]};p.s.press_activate(a.REF+'Nell');p.s.run(p.s.now+2);self.assertEqual(p.has(p.caps),30);self.assertEqual(len(p.s.sound_instances),len(instances))
 def test_keep_awards_no_caps(self):
  p,o,_,_=self.case(choice=1);self.assertTrue(o.vars['nellthanked']);self.assertEqual(p.has(p.caps),0)
 def test_original_question_followup_choices_preserved(self):
  for answer in [0,1]:
   with self.subTest(answer=answer):
    p,o,_,_=self.case(choice=2,offer=answer);self.assertTrue(o.vars['nellthanked']);self.assertEqual(p.has(p.caps),30 if answer==0 else 0)
 def test_absent_binding_is_legacy_caption(self):
  p,o,_,_=self.case('absent');self.assertEqual(p.has(p.caps),30);self.assertTrue(o.vars['nellthanked']);self.assertFalse([v for v in p.s.sound_instances.values()if v['sound'].editor_id=='SyntheticNellSound476'])
 def test_nohandle_refuses_without_caption_or_reward(self):
  p,o,shown,_=self.case('nohandle');self.assertFalse(shown);self.assertFalse(o.vars['nellthanked']);self.assertEqual(p.has(p.caps),0)
 def test_cancel_badanswers_and_context_loss_never_reward_initial_answer(self):
  for mode in ['cancel','combat','actor','alias','player','load','latehandle']:
   with self.subTest(mode=mode):
    p,o,shown,_=self.case(mode);self.assertFalse(o.vars['nellthanked']);self.assertEqual(p.has(p.caps),0)
 def test_unexpected_initial_answer_does_not_reward(self):
  p,o,_,_=self.case('badanswer');self.assertFalse(o.vars['nellthanked']);self.assertEqual(p.has(p.caps),0)
class Reservation482(unittest.TestCase):
 def case(self,mode):
  td=tempfile.TemporaryDirectory(prefix='reserve482-');self.addCleanup(td.cleanup);d=Path(td.name);shutil.copytree(a.SCRIPTS,d/'scripts');shutil.copyfile(SOURCE,d/'scripts/Act1Walk.psc')
  p=a.Person(self,coin=1,scripts=d/'scripts');s=p.s;o=s.quests['TLM_A1'].scripts[0];nell=s.placed[a.REF+'Nell'];other=s.placed[a.REF+'Abel'];voice=sim.VoiceType('SyntheticPrivateFemaleNoDefault482');o.props.update(nellsavedsound=sim.Sound('SyntheticNell482'),openingoriginalnell=nell,nellrecordedvoice=voice)
  if mode=='foreign':o.props['alias_nell'].ref=other
  if mode=='dead':nell.dead=True
  if mode in ['nellsavedsound','openingoriginalnell','nellrecordedvoice']:o.props[mode]=None
  before={name:(actor.activation_blocked,actor.voice_override)for name,actor in [('nell',nell),('other',other)]};s.invoke('TLM_A1','ConfigureRoadVoiceActivation',[],until=3)
  self.assertFalse([v for v in s.papyrus_log if v.startswith('error:')]);return p,o,nell,other,voice,before
 def test_normal_family_setup_reserves_original_nell_only(self):
  p,o,nell,other,voice,before=self.case('normal');self.assertTrue(nell.activation_blocked);self.assertIs(nell.voice_override,voice);self.assertEqual((other.activation_blocked,other.voice_override),before['other'])
 def test_foreign_alias_and_dead_original_unchanged(self):
  for mode in ['foreign','dead']:
   with self.subTest(mode=mode):
    p,o,nell,other,voice,before=self.case(mode);self.assertEqual((nell.activation_blocked,nell.voice_override),before['nell']);self.assertEqual((other.activation_blocked,other.voice_override),before['other'])
 def test_absent_optional_sound_original_or_voice_changes_nothing(self):
  for missing in ['nellsavedsound','openingoriginalnell','nellrecordedvoice']:
   with self.subTest(missing=missing):
    p,o,nell,other,voice,before=self.case(missing);self.assertEqual((nell.activation_blocked,nell.voice_override),before['nell']);self.assertEqual((other.activation_blocked,other.voice_override),before['other'])
if __name__=='__main__':unittest.main(verbosity=2)
