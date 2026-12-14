Scriptname TLM:MessageStageAlias extends ReferenceAlias
{Generic: when the player activates this alias's reference, show a message
and set a stage on the owning quest according to the button pressed.
Used for the SQ01 clues (E1, E2), the notice board and the stove.
COMPILES. RAN IN THE GAME on 2026-11-13 in one of its forms: a message
that is not a box, shown when the player activated a placed person, and
StageAlways set (docs/design/VERIFY_LOG.md, the fourteenth run). Its boxes
with buttons, ButtonStages and the two stage conditions have NOT run.

Button availability belongs in the Message form's button conditions, not here.}

Message Property MessageToShow Auto Const Mandatory

int[] Property ButtonStages Auto Const
{Stage to set for each button index. 0 (or no entry) means "do nothing",
e.g. for Cancel.}

int Property StageAlways = 0 Auto Const
{If above 0, this stage is set after the message whatever was pressed.
Use it for one-button observation messages.}

int Property RequireStageDone = 0 Auto Const
{If above 0, nothing happens until the owning quest has this stage done.}

string[] Property ResolvedText Auto Const
{Optional truthful feedback after the blocked stage; never changes an outcome.}

string[] Property NotYetText Auto Const
{Optional truthful feedback while RequireStageDone is not yet done: says what
the thing is for and that it is optional. Shows text only; sets no stage.}

int Property BlockIfStageDone = 0 Auto Const
{If above 0, nothing happens once the owning quest has this stage done.}

Event OnActivate(ObjectReference akActionRef)
	If akActionRef != Game.GetPlayer()
		Return
	EndIf
	Quest q = GetOwningQuest()
	If BlockIfStageDone > 0 && q.GetStageDone(BlockIfStageDone)
		If ResolvedText && ResolvedText.Length > 0
			Debug.MessageBox(ResolvedText[0])
		EndIf
		Return
	EndIf
	If RequireStageDone > 0 && !q.GetStageDone(RequireStageDone)
		If NotYetText && NotYetText.Length > 0
			Debug.MessageBox(NotYetText[0])
		EndIf
		Return
	EndIf
	int button = MessageToShow.Show()
	If ButtonStages && button >= 0 && button < ButtonStages.Length
		If ButtonStages[button] > 0
			q.SetStage(ButtonStages[button])
		EndIf
	EndIf
	If StageAlways > 0
		q.SetStage(StageAlways)
	EndIf
EndEvent
