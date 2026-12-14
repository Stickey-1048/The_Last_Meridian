"""Complete opening-preview controller tests with explicit synthetic dependencies.
The hide-overwrite double is adverse behavior, not certified native semantics.
No fixture build, game installation, SDK, assets or network is required.
"""
from pathlib import Path
import re,unittest
from sim import Session,Actor,ObjectReference,Form,Message,GlobalVariable
from test_sim import mini_plugin,quest,write_scripts
ROOT=Path(__file__).resolve().parents[2]
NATIVES=ROOT/"tools/papyrus_natives.json"
SOURCE=(ROOT/"scripts/Source/User/TLM/NightMailWalk.psc").read_text(encoding="utf-8")
ROAD="""Scriptname TLM:MQ02AQuest extends Quest
ReferenceAlias Property Alias_Lockridge Auto
int Property beginCalls = 0 Auto
int Property arriveCalls = 0 Auto
int Property result = 0 Auto
int Property trainValue = 0 Auto
int Property stampValue = 0 Auto
int Property pendingValue = 0 Auto
int Property yardPendingValue = 0 Auto
bool Property claimFree = true Auto
bool Property reported = false Auto
bool Property stampDelivered = false Auto
bool Property canSpeak = true Auto
bool Property dispatches = true Auto
int Property markValue = 0 Auto
bool Function Begin()
 beginCalls += 1
 Return Start()
EndFunction
bool Function Assigned()
 Return GetStageDone(20) || GetStageDone(21)
EndFunction
bool Function RoadOpen()
 Return IsRunning() && GetStageDone(10)
EndFunction
int Function Outcome()
 Return result
EndFunction
bool Function Unsettled()
 Return claimFree
EndFunction
int Function Pending()
 Return pendingValue
EndFunction
int Function PendingAtYard()
 Return yardPendingValue
EndFunction
int Function Train()
 Return trainValue
EndFunction
int Function Mail()
 Return 0
EndFunction
int Function Engine()
 Return 0
EndFunction
int Function StampDecision()
 Return stampValue
EndFunction
bool Function IsStampDelivered()
 Return stampDelivered
EndFunction
bool Function IsReported()
 Return reported
EndFunction
bool Function LockridgeCanSpeak()
 Return canSpeak
EndFunction
bool Function LockridgeDispatches()
 Return dispatches
EndFunction
int Function RoadMark()
 Return markValue
EndFunction
int Function YardAuthority()
 Return 0
EndFunction
bool Function IsStampBeingTaken()
 Return false
EndFunction
bool Function IsBillieReleased()
 Return false
EndFunction
bool Function ArriveAtYard(ObjectReference gate)
 arriveCalls += 1
 If !GetStageDone(10)
  SetStage(10)
  SetObjectiveDisplayed(10)
 EndIf
 Return true
EndFunction
bool Function SeenAt(ObjectReference who,ObjectReference where)
 Return who.GetParentCell() == where.GetParentCell() && who.GetDistance(where) <= 512.0
EndFunction
"""
MAIN="""Scriptname TLM:MQ01Quest extends Quest
bool Function DeliveryAcknowledged()
 Return true
EndFunction
"""
# The ordered source-owned aliases, as the normal builder creates them.
_SPEC=(ROOT/"tools/PluginBuilder/SpecNightMail.cs").read_text(encoding="utf-8")
_PIECES=_SPEC.split("public static readonly Piece[] Pieces =",1)[1].split("};",1)[0]
NAMES=re.findall(r'new\("([A-Za-z0-9_]+)"',_PIECES)
if len(NAMES)!=51 or len(set(NAMES))!=51:
 raise AssertionError("Expected the existing51 distinct ordered Night Mail aliases")

# Derive only the two-call inverse in memory; no external parent checkout.
_ORDERED_JOURNAL='  akRiver.SetObjectiveDisplayed(10,false)\n  If !InitialYardConversationCurrent249(akRiver,listener,generation) || akRiver.RoadMark() != mark || !InitialYardSpeakerCurrent249(akRiver,previewSpeaker) || generation != initialYardEpoch249 || listener != initialYardListener249\n   Return\n  EndIf\n  akRiver.SetObjectiveCompleted(10)'
_PARENT_JOURNAL='  akRiver.SetObjectiveCompleted(10)\n  If !InitialYardConversationCurrent249(akRiver,listener,generation) || akRiver.RoadMark() != mark || !InitialYardSpeakerCurrent249(akRiver,previewSpeaker) || generation != initialYardEpoch249 || listener != initialYardListener249\n   Return\n  EndIf\n  akRiver.SetObjectiveDisplayed(10,false)'
if SOURCE.count(_ORDERED_JOURNAL)!=1:
 raise AssertionError("Expected one reviewed opening-preview journal block")
PARENT=SOURCE.replace(_ORDERED_JOURNAL,_PARENT_JOURNAL,1)

class Preview(unittest.TestCase):
 def setup_world(self,preview=True):
  aliases=[{'Id':i,'Name':n,'Flags':[],'Scripts':[]}for i,n in enumerate(NAMES)]
  q=quest('Controller','TLM:NightMailWalk',aliases=aliases);road=quest('Road','TLM:MQ02AQuest',stages=[(10,0)],aliases=[{'Id':0,'Name':'Lockridge','Flags':[],'Scripts':[]}]);road['Objectives']=[{'Index':10,'Targets':[]}]
  s=Session(write_scripts({'NightMailWalk.psc':SOURCE,'MQ02AQuest.psc':ROAD,'MQ01Quest.psc':MAIN}),mini_plugin([q,road,quest('Main','TLM:MQ01Quest')]),None,NATIVES);s.enable_seconds={};q=s.quests['Controller'];q.running=True;r=s.quests['Road'];r.running=True;r.done=[10];r.displayed[10]=True;a=q.scripts[0];b=r.scripts[0]
  refs=[]
  for i,n in enumerate(NAMES):
   ref=Actor(Form(n,'Npc',has_model=True))if n in ['Lockridge','Billie','Dole','Rifle1','Rifle2','Rifle3']else ObjectReference(Form(n,'Activator',has_model=True))
   ref.cell=s.player.cell;ref.disabled=True;ref.pos=(float(i*10),0,0);q.aliases[i].ref=ref;refs.append(ref)
  travel=Message('PreviewTravel',True,[{'Text':'Travel to Iron Junction'},{'Text':'Not now'}]);greet=Message('PreviewGreeting',True,[{'Text':'Continue'}]);boundary=Message('PreviewBoundary',True,[{'Text':'Continue'}]);old=Message('OldAskTravel',True,[{'Text':'Travel'},{'Text':'Not now'}])
  props={'initialyardonly':preview,'initialyardon':[q.aliases[i]for i in range(2,7)],'initialyardtravel':travel,'initialyardgreeting':greet,'initialyardboundary':boundary,'asktravel':old,'tlm_mq02a':r,'tlm_mq01':s.quests['Main'],'zoneon':[q.aliases[i]for i in range(2,51)],'castfrom':[q.aliases[6]],'castinto':[r.aliases[0]],'castnames':['Lockridge']}
  for n in NAMES:
   if ('alias_'+n).lower()in a.script.properties:props[('alias_'+n).lower()]=q.aliases[NAMES.index(n)]
  # Explicitly bind every declared Alias_ property which has a matching actual stored name.
  for name in a.script.properties:
   if name.startswith('alias_'):
    actual=next((i for i,n in enumerate(NAMES)if name=='alias_'+n.lower()),None)
    if actual is not None:props[name]=q.aliases[actual]
  r.aliases[0].ref=refs[6];b.props['alias_lockridge']=r.aliases[0]
  done=GlobalVariable('Done');done.value=1;props['tlm_g_mq01_done']=done
  if not preview:props.pop('initialyardonly')
  a.props.update(props);s.quests['Main'].done=[50,60,100]
  return s,q,r,a,b,refs
 def invoke(self,s,name,args=()):
  got=s.invoke('Controller',name,list(args),until=s.now+12);self.assertFalse([p for p in s.papyrus_log if p.startswith('error:')]);return got
 def test_default_false_enables_original_zoneon_and_keeps_cast(self):
  s,q,r,a,b,refs=self.setup_world(False);self.assertFalse(a.props['initialyardonly']);a.props['initialyardon']=None;a.props['initialyardtravel']=None;self.assertTrue(self.invoke(s,'SetUp'));self.assertTrue(all(not x.disabled for x in refs[2:]));self.assertIs(r.aliases[0].ref,refs[6])
 def test_preview_enables_exact_five_and_refresh_cannot_enable_other_refs(self):
  s,q,r,a,b,refs=self.setup_world();self.assertTrue(self.invoke(s,'SetUp'));self.invoke(s,'Refresh');self.assertEqual([i for i,x in enumerate(refs)if not x.disabled],list(range(2,7)));self.assertIs(r.aliases[0].ref,refs[6])
 def test_missing_messages_or_wrong_release_list_refuses_before_begin(self):
  for key in ['initialyardtravel','initialyardgreeting','initialyardboundary','initialyardon']:
   with self.subTest(key=key):
    s,q,r,a,b,refs=self.setup_world();a.props[key]=None;self.assertFalse(self.invoke(s,'SetUp'));self.assertEqual(b.props['begincalls'],0);self.assertTrue(all(x.disabled for x in refs))
  s,q,r,a,b,refs=self.setup_world();a.props['initialyardon']=[q.aliases[i]for i in [2,4,3,5,6]];self.assertFalse(self.invoke(s,'SetUp'));self.assertEqual(b.props['begincalls'],0)
 def test_preview_travel_none_never_shows_old_prompt(self):
  s,q,r,a,b,refs=self.setup_world();a.props['initialyardtravel']=None;self.invoke(s,'Travel',[b]);self.assertEqual(s.messages_shown,[]);self.assertEqual(b.props['begincalls'],0)
 def test_preview_travel_not_now_has_no_setup_move_or_arrival(self):
  s,q,r,a,b,refs=self.setup_world();s.answers={'PreviewTravel':[1]};before=s.player.pos;self.invoke(s,'Travel',[b]);self.assertEqual(s.messages_shown,['PreviewTravel']);self.assertEqual(s.player.pos,before);self.assertEqual((b.props['begincalls'],b.props['arrivecalls']),(0,0));self.assertFalse(s.remote_events)
 def test_full_mode_retains_old_prompt(self):
  s,q,r,a,b,refs=self.setup_world(False);s.answers={'OldAskTravel':[1]};self.invoke(s,'Travel',[b]);self.assertEqual(s.messages_shown,['OldAskTravel']);self.assertEqual(b.props['begincalls'],0)
 def test_genuine_intro_completes_hides_find_objective_without_job_or_completion(self):
  s,q,r,a,b,refs=self.setup_world();a.vars['zonesup']=True;s.answers={'PreviewGreeting':[0],'PreviewBoundary':[0]};self.invoke(s,'UsedOnTheRoad',[b,5]);self.assertEqual(s.messages_shown,['PreviewGreeting','PreviewBoundary']);self.assertTrue(r.completed_objectives.get(10));self.assertFalse(r.displayed.get(10));self.assertEqual(r.done,[10]);self.assertFalse(r.completed);self.assertFalse(self.invoke(s,'InitialYardUnsettled249',[None]));self.assertFalse(s.remote_events)
 def test_unreleased_job_stamp_resume_controls_only_show_boundary(self):
  for who in [6,7,8,10,12,13,15,16,18,22,24,25,26]:
   with self.subTest(who=who):
    s,q,r,a,b,refs=self.setup_world();s.answers={'PreviewBoundary':[0]};self.invoke(s,'UsedOnTheRoad',[b,who]);self.assertEqual(s.messages_shown,['PreviewBoundary']);self.assertEqual(r.done,[10]);self.assertFalse(r.completed_objectives.get(10,False));self.assertEqual(b.props['result'],0)
 def test_load_or_changed_road_after_greeting_refuses_boundary_and_ui_writes(self):
  for fault in ['load','outcome','speaker','replacement','claim']:
   with self.subTest(fault=fault):
    s,q,r,a,b,refs=self.setup_world();s.answers={'PreviewGreeting':[0]}
    def box(name):
     if name!='PreviewGreeting':return
     if fault=='load':s.remote_event(s.player,'OnPlayerLoadGame',[])
     elif fault=='outcome':b.props['result']=41
     elif fault=='speaker':b.props['canspeak']=False
     elif fault=='replacement':r.aliases[0].ref=Actor(Form('Replacement','Npc',has_model=True))
     else:b.props['claimfree']=False
    s.on_box=box;self.invoke(s,'UsedOnTheRoad',[b,5]);self.assertEqual(s.messages_shown,['PreviewGreeting']);self.assertFalse(r.completed_objectives.get(10,False));self.assertTrue(r.displayed[10]);self.assertFalse(s.remote_events)
 def test_underfloor_callback_is_withheld_without_player_move(self):
  s,q,r,a,b,refs=self.setup_world();a.vars['zonesup']=True;before=s.player.pos;self.invoke(s,'Entered',[31]);self.assertEqual(s.player.pos,before);self.assertEqual(r.done,[10])
 def test_preview_explicit_travel_zero_stages_only_actual_arrival(self):
  s,q,r,a,b,refs=self.setup_world();r.done=[];s.answers={'PreviewTravel':[0]};self.invoke(s,'Travel',[b]);self.assertEqual(s.messages_shown,['PreviewTravel']);self.assertEqual(s.player.pos,refs[2].pos);self.assertEqual((b.props['begincalls'],b.props['arrivecalls']),(1,1));self.assertEqual(r.done,[10]);self.assertNotIn(20,r.done);self.assertNotIn(100,r.done);self.assertEqual(b.props['result'],0);self.assertFalse(s.remote_events)
 def test_preview_load_or_outcome_during_travel_prompt_cannot_start_or_move(self):
  for fault in ['load','outcome']:
   with self.subTest(fault=fault):
    s,q,r,a,b,refs=self.setup_world();s.answers={'PreviewTravel':[0]};before=s.player.pos
    def box(name):
     if name=='PreviewTravel':
      if fault=='load':s.remote_event(s.player,'OnPlayerLoadGame',[])
      else:b.props['result']=41
    s.on_box=box;self.invoke(s,'Travel',[b]);self.assertEqual(s.player.pos,before);self.assertEqual((b.props['begincalls'],b.props['arrivecalls']),(0,0));self.assertFalse(s.remote_events)
 def test_revisit_does_not_reactivate_completed_yardmaster_marker(self):
  s,q,r,a,b,refs=self.setup_world();s.answers={'PreviewGreeting':[0],'PreviewBoundary':[0]};self.invoke(s,'UsedOnTheRoad',[b,5]);self.assertTrue(r.completed_objectives[10]);self.assertFalse(r.displayed[10]);s.answers={'PreviewTravel':[0]};self.invoke(s,'Travel',[b]);self.assertTrue(r.completed_objectives[10]);self.assertFalse(r.displayed[10]);self.assertEqual(r.done,[10]);self.assertFalse(r.completed)
 def install_hide_overwrite(self,s,r,cancel=False):
  native=s.native;writes=[]
  def hook(gs,obj,ctx,name,args,frame,line):
   result=yield from native(gs,obj,ctx,name,args,frame,line)
   if obj is r and name.lower() in ['setobjectivedisplayed','setobjectivecompleted'] and args[0]==10:
    writes.append((name.lower(),args))
    if name.lower()=='setobjectivedisplayed' and args[1] is False:
     # Explicit adverse native-state double, motivated by actual260; not proved engine semantics.
     r.completed_objectives[10]=False
     if cancel:s.remote_event(s.player,'OnPlayerLoadGame',[])
   return result
  s.native=hook;return writes
 def test_actual_handler_survives_hide_overwrites_completion_and_parent_does_not(self):
  global SOURCE
  for source,expected in [(SOURCE,True),(PARENT,False)]:
   with self.subTest(corrected=(source!=PARENT)):
    saved=SOURCE;SOURCE=source
    try:s,q,r,a,b,refs=self.setup_world()
    finally:SOURCE=saved
    writes=self.install_hide_overwrite(s,r);s.answers={'PreviewGreeting':[0],'PreviewBoundary':[0]};self.invoke(s,'UsedOnTheRoad',[b,5])
    self.assertEqual(r.completed_objectives.get(10,False),expected);self.assertFalse(r.displayed[10]);self.assertEqual(r.done,[10]);self.assertEqual(b.props['result'],0);self.assertFalse(r.completed)
    self.assertEqual([n for n,args in writes],['setobjectivedisplayed','setobjectivecompleted'] if expected else ['setobjectivecompleted','setobjectivedisplayed'])
 def test_load_between_existing_writes_stops_completion_and_boundary(self):
  s,q,r,a,b,refs=self.setup_world();s.native_delay=0.02;writes=self.install_hide_overwrite(s,r,True);s.answers={'PreviewGreeting':[0],'PreviewBoundary':[0]};self.invoke(s,'UsedOnTheRoad',[b,5]);self.assertEqual([n for n,args in writes],['setobjectivedisplayed']);self.assertFalse(r.completed_objectives.get(10,False));self.assertEqual(s.messages_shown,['PreviewGreeting']);self.assertEqual(r.done,[10]);self.assertFalse(r.completed);self.assertEqual(b.props['result'],0)
if __name__=='__main__':unittest.main(verbosity=2)
