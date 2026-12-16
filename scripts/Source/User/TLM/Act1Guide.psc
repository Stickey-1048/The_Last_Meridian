Scriptname TLM:Act1Guide extends ReferenceAlias
{Development-only, optional directions. Activation reads state; it never sets
a stage, gives an item or resolves an encounter. Not evidence or world lettering.}

Quest Property TLM_MQ01 Auto Const Mandatory
int Property Place Auto Const Mandatory
bool Property Exterior = false Auto Const
{Only the exterior addon sets this; existing QASmoke guide copy stays unchanged.}
; 1 wreck, 2 caravan road, 3 Mercy Crossing.

Event OnActivate(ObjectReference akActionRef)
	If akActionRef != Game.GetPlayer()
		Return
	EndIf
	TLM:Act1Walk walk = GetOwningQuest() as TLM:Act1Walk
	If !walk || !walk.CanReadGuide()
		Return
	EndIf
	string here = "Wreck - the marshal and scattered papers."
	If Place == 2
		here = "Caravan road - the wagon and the Tellico Cutters."
	ElseIf Place == 3
		here = "Mercy Crossing - the timber posts and townsfolk."
		If Exterior
			here = "Mercy Crossing - the fenced cabin yard and townsfolk."
		EndIf
	EndIf
	; A tracked local task can outlive the main dispatch quest's stage60/100.
	; Read its real journal before offering roads; never advance either quest.
	Actor listener = akActionRef as Actor
	If !listener || walk.InquiryLoadOwned(listener) || walk.OpeningLoadOwned(listener)
		Return
	EndIf
	Quest inquiry = walk.FirstBrakeInquiry
	int inquiryStep = 0
	If inquiry
		bool inquiryDone = inquiry.IsCompleted()
		bool inquiryRunning = inquiry.IsRunning()
		bool askShown = inquiry.IsObjectiveDisplayed(10)
		bool askDone = inquiry.IsObjectiveCompleted(10)
		bool reportShown = inquiry.IsObjectiveDisplayed(20)
		bool reportDone = inquiry.IsObjectiveCompleted(20)
		If inquiryDone
			If !askDone || !reportDone || askShown || reportShown || !TLM_MQ01.GetStageDone(50) || !TLM_MQ01.GetStageDone(60)
				Return
			EndIf
		ElseIf inquiryRunning
			If !TLM_MQ01.GetStageDone(50) || !walk.InquiryMarkerBindings()
				Return
			EndIf
			If askShown && !askDone && !reportShown && !reportDone
				inquiryStep = 1
			ElseIf !askShown && askDone && reportShown && !reportDone
				inquiryStep = 2
			Else
				Return
			EndIf
		ElseIf askShown || askDone || reportShown || reportDone
			Return
		EndIf
	ElseIf Exterior
		; The real exterior inquiry binding must exist; legacy unbound copies stay unchanged.
		Return
	EndIf
	string next = ""
	; Completed flags, not numeric stage comparisons: an early town visit can
	; set 40/34 without the dispatch's stage20 ever having happened.
	If walk.HelpVisitUnfinished()
		; Owner: Act1Walk.TalkPritchard. helpReturnDue is set before his approach, so this says only that the
		; visit is unfinished; it does not claim where he is (approach failed or return failed both land here).
		next = "Next: your call for Pritchard's help is unfinished. Speak to Pritchard again when the road is clear. Gantt's dispatch is still handed to him at his cabin in Mercy Crossing."
	ElseIf inquiryStep == 1
		next = "Next: ask Ada Pike in Mercy Crossing when the railway last bought brake shoes. Then bring her account to Pritchard at his cabin."
	ElseIf inquiryStep == 2
		next = "Next: return to Pritchard's cabin in Mercy Crossing. Report Ada's account by choosing 'That's what she told me.'"
	ElseIf Exterior && Place == 3 && inquiryStep == 0 && walk.CanRevisitBrakeOffer(listener,inquiry,TLM_MQ01)
		next = "The brake inquiry is optional. Talk to Pritchard again at his cabin about Ada's brake repairs. Choose 'I'll ask Ada.' to accept.\n\nTo travel, use the clipboards on the supply crate beside the weapons bench."
	ElseIf TLM_MQ01.GetStageDone(60)
		; NIGHT-MAIL-STORY-001 (its order): in this candidate Greenwater and Iron Junction are playable.
		next = "Asking Pritchard about a road gives information; it does not start the journey. In Mercy Crossing, use the clipboards on the supply crate beside the weapons bench. 'Road to Iron Junction' offers 'Travel to Iron Junction'; 'Road to Greenwater' offers 'Travel to Greenwater'. Choose that destination's Travel button to leave Mercy. You can ask Pritchard about another road on a later visit."
	ElseIf !TLM_MQ01.GetStageDone(20)
		If Place == 1
			next = "Next: look on the wooden barrel beside Gantt for the dispatch case. Other papers are optional evidence; this guide is only help."
		Else
			next = "Next: return to the wreck and look on the wooden barrel beside Gantt for the dispatch case. Other papers are optional evidence; this guide is only help."
		EndIf
	ElseIf TLM_MQ01.GetStageDone(50)
		next = "Next: speak to Owen Pritchard again to finish the dispatch hand-off. Continue dismisses each reply."
	ElseIf TLM_MQ01.GetStageDone(40) || Place == 3
		next = "Next: speak to Sheriff Owen Pritchard in Mercy Crossing and hand over the marshal's dispatch."
	Else
		next = "Next: take the dispatch to Sheriff Owen Pritchard in Mercy Crossing, beyond the timber posts. The caravan by the road is optional: Fight means combat; Leave does not itself start a fight."
		If Exterior
			next = "Next: find Sheriff Pritchard in the fenced cabin yard beyond the timber gateway. The caravan by the wooden road posts is optional. Fight starts combat; Leave does not. To bypass the hold-up, keep east of it."
		EndIf
	EndIf
	If akActionRef != Game.GetPlayer() || !walk.CanReadGuide() || walk.InquiryLoadOwned(listener) || walk.OpeningLoadOwned(listener)
		Return
	EndIf
	Debug.MessageBox("DEMO GUIDE - DIRECTIONS\n" + here + "\n\n" + next)
EndEvent
