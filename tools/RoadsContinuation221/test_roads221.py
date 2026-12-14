"""Focused stand-in tests, not native QA. Actual inquiry handler/owner cleanup/load event;
Sound.Play/Stop and strict actor eligibility are explicit native stubs; media ownership is actual source. Existing MercyBriefing runs intact."""
from pathlib import Path
import sys,re,json,unittest
H=Path(__file__).resolve().parent; T=H.parents[1]
sys.path.insert(0,str(T/'tools/papyrus_sim'))
from sim import Session,Actor,Form,Message,GlobalVariable
from test_sim import mini_plugin,quest,write_scripts
S=(T/'scripts/Source/User/TLM/Act1Walk.psc').read_text(encoding='utf-8')
P=S
for edit in reversed(json.loads((H/'inverse_edits221.json').read_text(encoding='utf-8'))):
 if P.count(edit['after'])!=1:raise RuntimeError('Exact221 inverse selector required')
 P=P.replace(edit['after'],edit['before'],1)
import hashlib
if hashlib.sha256(P.encode('utf-8')).hexdigest().upper()!='8F4159484A040062D1EAEF9F2EDE9C46913271A40CB9DA017BC2F85FA5B4F8B4':
 raise RuntimeError('Counterfactual must recover exact215 canonical source')
def fn(name,source=S):
 m=re.search(r'(?mi)^(?:\w+ )?Function '+name+r'\([^\n]*\n',source); assert m,name
 end=source.index('EndFunction',m.start())+len('EndFunction')
 return source[m.start():end]+'\n'
def event():
 start=S.index('Event Actor.OnPlayerLoadGame(');return S[start:S.index('EndEvent',start)+8]+'\n'
PRE='''Scriptname Test221 extends Quest
Quest Property FirstBrakeInquiry Auto
Quest Property TLM_MQ01 Auto
GlobalVariable Property TLM_G_MQ01_Done Auto
Quest Property BriefQuest Auto
Quest Property Probe Auto
Message Property SayInquiryReport Auto
Message Property SayInquiryReported Auto
Message Property HandOffMessage Auto
Sound Property RecordedRoadHandOff Auto
Actor Property OpeningOriginalPike Auto
int WHO_PRITCHARD = 5 Const
int WHO_DUNMORE = 1 Const
int openingVoiceWho = 5
bool inquiryBusy = false
int inquiryEpoch = 2
int inquiryRegisterEpoch = -1
int inquiryState = 3
Actor inquiryPlayer
Actor inquirySpeaker
bool openingVoicePending = false
int openingVoiceInstance = -1
int openingVoiceEpoch = 7
Actor openingVoicePlayer
Actor openingVoiceSpeaker
int openingVoiceInquiryEpoch = -1
float openingVoiceLeft = 0.0
bool talking = true
bool Function InquiryBindings()
 Return true
EndFunction
bool Function CanDecide()
 Return false
EndFunction
bool Function InquiryParticipants(Actor a,int role,Actor p)
 Return Probe.IsRunning()
EndFunction
bool Function InquiryActorAvailable(int role)
 Return true
EndFunction
bool Function InquiryMarkerBindings()
 Return true
EndFunction
Actor Function InquiryActor(int role)
 Return inquirySpeaker
EndFunction
Function Report()
 Debug.Trace("OLD_LEDGER")
EndFunction
Message Function HandOffLine()
 Return HandOffMessage
EndFunction
TLM:MercyBriefing Function Briefing()
 Return BriefQuest as TLM:MercyBriefing
EndFunction
bool Function OpeningVoiceContext(Actor speakerActor,Actor listener,int generation,int role)
 Return Probe.IsRunning() && generation == openingVoiceEpoch
EndFunction
'''
NAMES=['OfferFirstBrakeInquiry','BeginInquiry','FinishInquiry','InquiryContext','OpeningInquiryCurrent','InquiryLoadOwned','OpeningLoadOwned','OpeningVoiceLoaded','ReconcileInquiryObjectives','InquiryRoadHandoffOwned221','FinishedInquiryRoadsContext221','OfferBriefing','ShowOpeningRecording','StopOpeningRecording','FinishOpeningVoiceRequest']
SCRIPT=PRE+'\n'.join(fn(n) for n in NAMES)+event()
MB=(T/'scripts/Source/User/TLM/MercyBriefing.psc').read_text()
MQ='''Scriptname TLM:MQ01Quest extends Quest
bool Function DeliveryAcknowledged()
 Return true
EndFunction
'''
class Roads221(unittest.TestCase):
 def run_case(self,mode='valid',b73=0,handoff=0,hub=3,sound=False):
  qs=[quest('Section','Test221'),quest('Inquiry',''),quest('Main','TLM:MQ01Quest'),quest('Brief','TLM:MercyBriefing'),quest('Probe','')]+[quest(n,'') for n in ['RailRoad','RiverRoad','HollowRoad']]
  qs[1]['Objectives']=[{'Index':10},{'Index':20}];qs[3]['Objectives']=[{'Index':10}]
  qs[3]['Stages']=[{'Index':i,'CompleteQuest':False,'Items':0} for i in [10,20]];qs[3]['Aliases']=[{'Id':0,'Name':'Briefer','Flags':[],'Scripts':[]}]
  s=Session(write_scripts({'Test221.psc':SCRIPT,'Mercy.psc':MB,'Main.psc':MQ}),mini_plugin(qs),None,T/'tools/papyrus_natives.json')
  a=s.quests['Section'].scripts[0];mb=s.quests['Brief'].scripts[0]
  actor=Actor(Form('OriginalSheriff','Npc',has_model=True));actor.cell=s.player.cell
  done=GlobalVariable('Done');done.value=0 if mode=='briefing-refuses' else 1
  def msg(name,n=1):return Message(name,True,[{'Text':str(i),'Conditions':[]} for i in range(n)])
  report=msg('Report');reported=msg('B73',2);handoffmsg=msg('Handoff',1);hubmsg=msg('Hub',4);rail=msg('Rail');river=msg('River');pike=msg('Pike',2)
  a.props.update(firstbrakeinquiry=s.quests['Inquiry'],tlm_mq01=s.quests['Main'],tlm_g_mq01_done=done,briefquest=s.quests['Brief'],probe=s.quests['Probe'],sayinquiryreport=report,sayinquiryreported=reported,handoffmessage=handoffmsg,recordedroadhandOff=Form('Audio','Sound') if sound else None)
  # Keys are case insensitive in the interpreter's property store.
  a.props['recordedroadhandOff'.lower()]=a.props.pop('recordedroadhandOff')
  mb.props.update(tlm_mq01=s.quests['Main'],tlm_g_mq01_done=done,alias_briefer=s.quests['Brief'].aliases[0],reviewcopy=Form('Copy','Book'),hubline=hubmsg,railline=rail,riverline=river,pikeline=pike,docketline=msg('Docket',2),docketissuedline=msg('Issued'),copyissuednote=msg('CopyNote'),copypendingnote=msg('PendingNote'))
  s.quests['Section'].running=True;s.quests['Main'].done=[50,60,100];s.quests['Main'].running=True;s.quests['Inquiry'].running=True;s.quests['Probe'].running=True
  s.answers.update(Report=[0],B73=[max(0,b73)],Handoff=[max(0,handoff)],Hub=[hub],Rail=[0],River=[0],Pike=[1])
  native=s.native;injected=False;handoff_seen=False;participant_reads=0
  def actual_load():
   yield from s.call(a,a.script.functions['actor.onplayerloadgame'],[s.player])
  def hook(gs,obj,ctx,name,args,frame,line):
   nonlocal injected,handoff_seen,participant_reads
   n=name.lower()
   if n=='play':return 17
   if n=='stopinstance':return None
   if n=='completequest':obj.completed=True;return None
   if n=='show' and obj in [reported,handoffmsg]:
    s.messages_shown.append(obj.editor_id)
    if obj is handoffmsg:
     handoff_seen=True
     if mode=='load-handoff':injected=True;yield from actual_load()
     if mode=='new-owner-handoff':
      a.vars.update(inquiryepoch=44,inquirybusy=True,inquiryplayer=s.player,inquiryspeaker=actor);injected=True
     return handoff
    return b73
   if n=='isrunning' and obj is s.quests['Probe']:
    participant_reads+=1
    if handoff_seen and not injected:
     if mode=='load-after-handoff':injected=True;yield from actual_load()
     elif mode=='voice-owner-after-handoff':a.vars['openingvoicepending']=True;injected=True
     elif mode=='voice-epoch-after-handoff':a.vars['openingvoiceepoch']=8;injected=True
     elif mode=='strict-after-handoff':return False
     elif mode=='final-context-loss' and not a.vars['inquirybusy']:return False
    return True
   if n=='unregisterforremoteevent' and mode=='load-cleanup' and not injected:
    injected=True;yield from actual_load()
   if n in ['additem','removeitem','moveto','setposition','setangle']:raise AssertionError('Unexpected effect '+n)
   return (yield from native(gs,obj,ctx,name,args,frame,line))
  s.native=hook
  before={n:(list(s.quests[n].done),s.quests[n].running,dict(s.quests[n].displayed)) for n in ['RailRoad','RiverRoad','HollowRoad']}
  ret=s.invoke('Section','OfferFirstBrakeInquiry',[actor,False],until=5)
  self.assertTrue(ret);self.assertEqual([x for x in s.papyrus_log if x.startswith('error:')],[])
  self.assertEqual(before,{n:(list(s.quests[n].done),s.quests[n].running,dict(s.quests[n].displayed)) for n in before})
  self.assertTrue(s.quests['Inquiry'].completed)
  return s,a,injected
 def test_inverse_all_unrelated_source_literal(self):
  back=S
  for e in reversed(json.loads((H/'inverse_edits221.json').read_text())):
   self.assertEqual(back.count(e['after'].replace('\r\n','\n')),1);back=back.replace(e['after'].replace('\r\n','\n'),e['before'].replace('\r\n','\n'),1)
  self.assertEqual(back,P)
 def test_explicit_roads_continue_opens_actual_hub_and_defer_no_road(self):
  for sound in [False,True]:
   with self.subTest(sound=sound):
    s,a,_=self.run_case(sound=sound);self.assertEqual(s.messages_shown,['Report','B73','Handoff','Hub']);self.assertEqual(any('BORROW inquiryEpoch=3' in x for x in s.papyrus_log),sound);self.assertNotIn(20,s.quests['Brief'].done)
 def test_existing_hub_can_show_one_road_leaf_without_starting_road(self):
  s,_,_=self.run_case(hub=0);self.assertEqual(s.messages_shown,['Report','B73','Handoff','Hub','Rail']);self.assertIn(20,s.quests['Brief'].done)
 def test_existing_offer_refusal_is_not_retried(self):
  s,a,_=self.run_case('briefing-refuses');self.assertEqual(s.messages_shown,['Report','B73','Handoff']);self.assertFalse(s.quests['Brief'].running)
 def test_b73_defer_invalid_and_handoff_defer_invalid_do_not_open_hub(self):
  for b,h in [(1,0),(-1,0),(9,0),(0,-1),(0,1),(0,9)]:
   with self.subTest(b=b,h=h):
    s,_,_=self.run_case(b73=b,handoff=h);self.assertNotIn('Hub',s.messages_shown)
 def test_actual_load_during_none_handoff_and_after_true_answer_refuses_hub(self):
  for mode in ['load-handoff','load-after-handoff']:
   for sound in [False,True]:
    with self.subTest(mode=mode,sound=sound):
     s,a,inj=self.run_case(mode,sound=sound);self.assertTrue(inj);self.assertEqual(a.vars['inquiryepoch'],4);self.assertNotIn('Hub',s.messages_shown)
     if sound:self.assertEqual(a.vars['openingvoiceepoch'],8)
 def test_actual_load_during_original_cleanup_advances_again_and_refuses_hub(self):
  s,a,inj=self.run_case('load-cleanup');self.assertTrue(inj);self.assertEqual(a.vars['inquiryepoch'],5);self.assertNotIn('Hub',s.messages_shown)
 def test_newer_owner_voice_owner_epoch_or_strict_guard_loss_refuses_hub(self):
  for mode in ['new-owner-handoff','voice-owner-after-handoff','voice-epoch-after-handoff','strict-after-handoff','final-context-loss']:
   with self.subTest(mode=mode):
    s,a,_=self.run_case(mode);self.assertNotIn('Hub',s.messages_shown)
    if mode=='new-owner-handoff':self.assertEqual(a.vars['inquiryepoch'],44);self.assertTrue(a.vars['inquirybusy'])
if __name__=='__main__':unittest.main(verbosity=2)
