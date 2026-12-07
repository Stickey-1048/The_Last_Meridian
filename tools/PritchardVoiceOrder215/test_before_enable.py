"""Actual extracted Begin/Preserve/SwitchOn; unrelated startup dependencies stubbed, not game proof."""
from pathlib import Path
import json,re,sys,tempfile,unittest
H=Path(__file__).resolve().parent;W=H.parents[1]
sys.path.insert(0,str(W/'tools/papyrus_sim'))
import sim
CANDIDATE=(W/'scripts/Source/User/TLM/Act1Walk.psc').read_text(encoding='utf-8')
# Exact old-order counterfactual; do not assume a frozen external checkout exists.
new_order=' ConfigureRoadVoiceActivation()\n\tPreservePritchardVoice()\n\tSwitchOn()'
old_order=' ConfigureRoadVoiceActivation()\n\tSwitchOn()'
late_slot='\tSettleMarshal()\n\tOpenTheRoad()'
old_late_slot='\tSettleMarshal()\n\tPreservePritchardVoice()\n\tOpenTheRoad()'
if CANDIDATE.count(new_order)!=1 or CANDIDATE.count(late_slot)!=1:
 raise RuntimeError('Expected exact215 startup ordering; update the counterfactual deliberately')
PARENT=CANDIDATE.replace(new_order,old_order).replace(late_slot,old_late_slot)
def function(source,name):
 start=re.search(r'^Function '+name+r'\(',source,re.M).start();end=source.index('EndFunction',start)+len('EndFunction');return source[start:end]
STUB="""Scriptname Mini215 extends Quest
bool begun = false
int PEOPLE_SECONDS = 1
Quest Property TLM_MQ01 Auto
ReferenceAlias Property Alias_Pritchard Auto
ReferenceAlias Property Alias_AmbushSight Auto
ReferenceAlias Property Alias_TownGate Auto
ReferenceAlias[] Property Everything Auto
VoiceType Property PritchardOriginalVoice Auto
Message Property SayBegin Auto
int Function CastAll()
 Return 0
EndFunction
Function ConfigurePritchardActivation()
EndFunction
Function ConfigurePikeActivation()
EndFunction
Function ConfigureRoadVoiceActivation()
EndFunction
int Function WaitForPeople(float seconds, float[] seen)
 Return 0
EndFunction
"""
for name in ['SettleMarshal','OpenTheRoad','WearPipBoy','OpenGreenwater','OpenNightMail','OpenRedHollow','OpenFourFlags','OpenBlackLedger']:
 STUB+='Function '+name+'()\nEndFunction\n'
class BeforeExposure(unittest.TestCase):
 def case(self,source=CANDIDATE,voice_bound=True):
  td=tempfile.TemporaryDirectory(prefix='voice215-');self.addCleanup(td.cleanup);folder=Path(td.name)
  text=STUB+'\n'.join(function(source,name)for name in['Begin','PreservePritchardVoice','SwitchOn'])
  (folder/'Mini215.psc').write_text(text,encoding='utf8')
  (folder/'MQ01Quest.psc').write_text('Scriptname TLM:MQ01Quest extends Quest\nFunction RegisterDemoPresentation(Quest ignored)\nEndFunction\n',encoding='utf8')
  (folder/'p.json').write_text(json.dumps({'Records':[],'Messages':[],'Cells':[],'Npcs':[],'Quests':[{'EditorId':'MiniQ','Flags':[],'Stages':[],'Objectives':[],'Aliases':[],'Scripts':[{'Name':'Mini215','Props':[]}]}]}))
  s=sim.Session(folder,folder/'p.json',None,W/'tools/papyrus_natives.json');q=s.quests['MiniQ'];q.running=True;q.done.append(10);inst=q.scripts[0]
  actor=sim.Actor(sim.Form('OriginalSheriff','Npc',True));actor.disabled=True;old=sim.VoiceType('NativeDefault');wanted=sim.VoiceType('OriginalPrivateB88');actor.voice_override=old
  alias=sim.Alias(q,{'Id':18,'Name':'Pritchard','Flags':[]});alias.ref=actor
  inst.props.update(tlm_mq01=q,alias_pritchard=alias,everything=[alias],pritchardoriginalvoice=wanted if voice_bound else None)
  exposed=[];overrides=[];enable=s.n_objectreference_enablenowait;override=s.n_actor_setoverridevoicetype
  def capture_enable(ref,context):
   exposed.append((ref,ref.voice_override,ref.disabled));return enable(ref,context)
  def capture_override(ref,context,voice):
   overrides.append((ref,voice,ref.disabled));return override(ref,context,voice)
  s.n_objectreference_enablenowait=capture_enable;s.n_actor_setoverridevoicetype=capture_override
  s.invoke('MiniQ','Begin',[])
  return s,actor,old,wanted,exposed,overrides
 def test_voice_is_assigned_while_disabled_before_first_enable(self):
  s,a,old,wanted,exposed,overrides=self.case()
  self.assertEqual(exposed,[(a,wanted,True)]);self.assertEqual(overrides,[(a,wanted,True)])
 def test_parent_counterfactual_exposes_previous_voice(self):
  s,a,old,wanted,exposed,overrides=self.case(PARENT)
  self.assertEqual(exposed,[(a,old,True)]);self.assertEqual(len(overrides),1)
 def test_absent_optional_voice_keeps_existing_behaviour_without_fake_voice(self):
  s,a,old,wanted,exposed,overrides=self.case(voice_bound=False)
  self.assertEqual(exposed,[(a,old,True)]);self.assertEqual(overrides,[])
 def test_second_begin_never_repeats_enable_or_override(self):
  s,a,old,wanted,exposed,overrides=self.case();s.invoke('MiniQ','Begin',[])
  self.assertEqual(len(exposed),1);self.assertEqual(len(overrides),1)
if __name__=='__main__':unittest.main(verbosity=2)

