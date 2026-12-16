"""Optional help is repeatable and read-only; this is not visual/game proof."""
import unittest
from test_act1 import Person, need_act1_build, REF, SCRIPTS, PLUGIN, VANILLA, NATIVES
from sim import Session, run_scenario

class DemoGuide(unittest.TestCase):
    def setUp(self):
        self.data = need_act1_build(self)

    def read(self, p, place):
        before = len(p.s.message_boxes)
        p.press(place)
        self.assertEqual(len(p.s.message_boxes), before + 1)
        return p.s.message_boxes[-1]

    def test_three_distinct_help_objects_are_disabled_until_demo_and_repeatable(self):
        s = Session(SCRIPTS, PLUGIN, VANILLA, NATIVES)
        for name in ('GuideWreck', 'GuideRoad', 'GuideMercy'):
            self.assertTrue(s.placed[REF + name].disabled)
        p = Person(self)
        for guide, place in [('GuideWreck', 'Wreck'), ('GuideRoad', 'Caravan road'), ('GuideMercy', 'Mercy Crossing')]:
            for _ in range(2):
                text = self.read(p, guide)
                self.assertIn(place, text)
                self.assertIn('dispatch case', text)
                self.assertIn('this guide is only help', text)
        self.assertEqual(p.has(p.caps), 0)
        self.assertFalse(p.state.has_dispatch)

    def test_early_town_stage34_without_dispatch_redirects_to_wreck(self):
        p = Person(self)
        p.to_town()
        self.assertIn(34, p.s.quests['TLM_MQ01'].done)
        self.assertNotIn(20, p.s.quests['TLM_MQ01'].done)
        self.assertIn('return to the wreck', self.read(p, 'GuideMercy'))

    def test_exterior_copy_flag_keeps_help_read_only_and_uses_the_fenced_yard_route(self):
        import json
        from sim import Quest, Alias
        from test_sim import ROOT
        p = Person(self, scripts=SCRIPTS)
        for alias in p.s.quests['TLM_A1'].aliases.values():
            if alias.name in ('GuideWreck', 'GuideRoad', 'GuideMercy'):
                for script in alias.scripts:
                    script.props['exterior'] = True
        # Base PluginBuilder deliberately has no world-only inquiry. Exterior
        # without that binding must refuse, not silently become a legacy copy.
        owner = p.s.quests['TLM_A1'].scripts[0]
        self.assertIsNone(owner.props.get('firstbrakeinquiry'))
        before = len(p.s.message_boxes)
        p.press('GuideMercy')
        self.assertEqual(len(p.s.message_boxes), before)
        # Project the existing scriptless world journal's metadata, not earned
        # progress. It stays unstarted with both objectives untouched.
        spec = json.loads((ROOT / 'tools/FirstBrakeInquiry/contract.json').read_text())['quest']
        self.assertIsNone(spec['script'])
        self.assertEqual([row['id'] for row in spec['objectives']], [10, 20])
        self.assertEqual([(row['id'], row['name'], row['original']) for row in spec['aliases']],
                         [(0, 'Pike', 'TLMWorldSlice.esp:911'), (1, 'Pritchard', 'TLMWorldSlice.esp:910')])
        journal = Quest({'EditorId': spec['editorId'], 'Flags': ['WarnOnAliasFillFailure'],
                         'Stages': [], 'Objectives': [{'Index': row['id']} for row in spec['objectives']]})
        for row in spec['aliases']:
            alias = Alias(journal, {'Id': row['id'], 'Name': row['name'], 'Flags': row['flags']})
            alias.ref = p.s.placed[REF + row['name']]
            journal.aliases[row['id']] = alias
        self.assertNotIn(journal.editor_id, p.s.quests)
        p.s.quests[journal.editor_id] = p.s.forms[journal.editor_id] = journal
        owner.props['firstbrakeinquiry'] = journal
        self.assertIn('fenced cabin yard', self.read(p, 'GuideMercy'))
        p.press('Dispatch', events=['take_dispatch'])
        before = list(p.s.quests['TLM_MQ01'].done)
        text = self.read(p, 'GuideWreck')
        self.assertIn('timber gateway', text)
        self.assertIn('wooden road posts', text)
        self.assertIn('keep east', text)
        self.assertNotIn('marked route', text)
        self.assertNotIn('timber posts', text)
        self.assertEqual(p.s.quests['TLM_MQ01'].done, before)
        self.assertFalse(journal.running)
        self.assertFalse(journal.completed)
        self.assertEqual(journal.done, [])
        self.assertEqual(journal.displayed, {})
        self.assertEqual(journal.completed_objectives, {})

    def test_dispatch_then_town_points_to_pritchard_without_delivering(self):
        p = Person(self)
        p.press('Dispatch', events=['take_dispatch'])
        self.assertIn('take the dispatch', self.read(p, 'GuideWreck'))
        self.assertIn('hand over', self.read(p, 'GuideMercy'))
        self.assertNotIn(40, p.s.quests['TLM_MQ01'].done)
        p.to_town()
        self.assertIn('hand over', self.read(p, 'GuideMercy'))
        self.assertNotIn(50, p.s.quests['TLM_MQ01'].done)

    def test_mid_handoff_repeats_instruction_without_advancing(self):
        p = Person(self)
        p.press('Dispatch', events=['take_dispatch'])
        p.to_town()
        p.s.quests['TLM_MQ01'].done.append(50)
        # Isolated state query: no model event is asserted by this guide.
        before = list(p.s.quests['TLM_MQ01'].done)
        p.s.press_activate(REF + 'GuideMercy')
        p.pause()
        self.assertIn('speak to Owen Pritchard again', p.s.message_boxes[-1])
        self.assertEqual(p.s.quests['TLM_MQ01'].done, before)

    def test_completion_wins_even_without_dispatch_and_never_offers_fake_routes(self):
        p = Person(self)
        p.s.quests['TLM_MQ01'].done.append(60)
        before = list(p.s.quests['TLM_MQ01'].done)
        p.s.press_activate(REF + 'GuideWreck')
        p.pause()
        text = p.s.message_boxes[-1]
        # GREENWATER-STORY-001 (order, item 1): in this candidate one road is playable, and the guide says which
        # and where; it still offers no route that does not exist.
        self.assertIn("Asking Pritchard about a road gives information; it does not start the journey.", text)
        self.assertIn("'Road to Iron Junction' offers 'Travel to Iron Junction'", text)
        self.assertIn("'Road to Greenwater' offers 'Travel to Greenwater'", text)
        self.assertNotIn('not implemented', text)
        self.assertNotIn('search the ground', text)
        self.assertEqual(p.s.quests['TLM_MQ01'].done, before)

    def test_nonplayer_activation_and_audit_never_show_guide(self):
        p = Person(self)
        guide = p.s.placed[REF + 'GuideWreck']
        before = len(p.s.message_boxes)
        p.s.ref_event(guide, 'OnActivate', [p.s.placed[REF + 'Pritchard']], 0)
        p.pause()
        self.assertEqual(len(p.s.message_boxes), before)
        audit = run_scenario(12, SCRIPTS, PLUGIN, VANILLA, NATIVES)
        self.assertEqual(audit.message_boxes, [])

    def test_guide_source_has_no_quest_inventory_or_actor_mutators(self):
        import re
        source = (SCRIPTS / 'Act1Guide.psc').read_text()
        self.assertEqual(set(re.findall(r'\.(\w+)\(', source)),
                         {'GetPlayer', 'CanReadGuide', 'GetStageDone', 'MessageBox',
                          'IsRunning', 'IsCompleted', 'IsObjectiveDisplayed', 'IsObjectiveCompleted',
                          'InquiryLoadOwned', 'OpeningLoadOwned', 'InquiryMarkerBindings',
                          'HelpVisitUnfinished', 'CanRevisitBrakeOffer'})
        a1 = next(q for q in self.data['Quests'] if q['EditorId'] == 'TLM_A1')
        guides = a1['Aliases'][33:36]
        old_prefix = ['Marshal', 'Dispatch', 'Revolver', 'Journal', 'Ledger', 'BrakeShoes', 'DrawBar',
                      'AmbushSight', 'AmbushCenter', 'Wagon', 'Nell', 'Abel', 'Dunmore', 'Cutter1', 'Cutter2', 'Cutter3',
                      'TownGate', 'Talbot', 'Pritchard', 'Pike', 'Vane', 'Keene', 'Haskell', 'NoticeBoard', 'Stove', 'CaravanYard',
                      'DecorWreckOuter', 'DecorWreckRear', 'DecorRoadLeft', 'DecorRoadRight', 'DecorMercyLeft', 'DecorMercyRight', 'DecorMercyCounter']
        # Preserve the original33 prefix, followed by the exact Guide3+Help6 suffix.
        self.assertEqual([a['Name'] for a in a1['Aliases'][:33]], old_prefix)
        self.assertEqual([a['Name'] for a in a1['Aliases'][33:]],
                         ['GuideWreck', 'GuideRoad', 'GuideMercy', 'HelpApproach',
                          'HelpWithdrawA', 'HelpWithdrawB', 'HelpWithdrawC', 'HelpWithdrawD', 'HelpHome'])
        self.assertEqual([a['Name'] for a in guides], ['GuideWreck', 'GuideRoad', 'GuideMercy'])
        for alias in guides:
            self.assertEqual(alias['Scripts'][0]['Name'], 'TLM:Act1Guide')
        activators = {a['EditorId']: a for a in self.data['Records']}
        for name in ('GuideWreck', 'GuideRoad', 'GuideMercy'):
            self.assertIn('Demo guide', activators['TLM_ACTI_' + name]['Name'])

    def test_brake_offer_predicate_only_reads_state(self):
        import re
        source = (SCRIPTS / 'Act1Walk.psc').read_text()
        start = 'bool Function CanRevisitBrakeOffer('
        self.assertEqual(source.count(start), 1)
        body = source.split(start, 1)[1].split('EndFunction', 1)[0]
        body = '\n'.join(line.split(';', 1)[0] for line in body.splitlines())
        self.assertEqual(set(re.findall(r'\b(\w+)\(', body)),
                         {'CanReadGuide', 'InquiryBindings', 'GetStageDone', 'DeliveryAcknowledged',
                          'GetItemCount', 'InquiryActor', 'InquiryActorAvailable', 'IsInCombat',
                          'IsDead', 'IsDisabled', 'IsObjectiveDisplayed', 'IsObjectiveCompleted',
                          'IsActive', 'IsCompleted', 'IsRunning', 'GetPlayer'})
        for line in body.splitlines():
            if re.search(r'(?<![=!<>])=(?!=)', line):
                self.assertRegex(line, r'^\s*(int|Actor|TLM:MQ01Quest) \w+ = ')

    def test_deferred_brake_offer_can_be_found_without_starting_it(self):
        """Project the exterior bindings, then earn each conversation through actual script calls."""
        import json
        from pathlib import Path
        from sim import Quest, Alias, Message

        root = Path(__file__).resolve().parents[2]
        spec = json.loads((root / 'tools/FirstBrakeInquiry/contract.json').read_bytes())
        p = Person(self, coin=99)
        s = p.s
        owner = s.quests['TLM_A1'].scripts[0]
        quest = spec['quest']
        j = Quest({'EditorId': quest['editorId'], 'Flags': ['WarnOnAliasFillFailure'],
                   'Stages': [], 'Objectives': [{'Index': row['id']} for row in quest['objectives']]})
        for row in quest['aliases']:
            alias = Alias(j, {'Id': row['id'], 'Name': row['name'], 'Flags': row['flags']})
            alias.ref = s.placed[REF + row['name']]
            j.aliases[row['id']] = alias
        self.assertNotIn(j.editor_id, s.quests)
        s.quests[j.editor_id] = s.forms[j.editor_id] = j
        j.active = False
        owner.props.update(firstbrakeinquiry=j, blackledgeroriginalsheriff=s.placed[REF + 'Pritchard'],
                           openingoriginalpike=s.placed[REF + 'Pike'])
        for msg in spec['messages']:
            key = msg['property']
            owner.props[key.lower()] = Message('TLM_MSG_' + key, True, [
                {'Text': button, 'Conditions': []} for button in msg['buttons']])
        for alias in s.quests['TLM_A1'].aliases.values():
            if alias.name in ('GuideMercy', 'GuideWreck', 'GuideRoad'):
                alias.scripts[0].props['exterior'] = True
        original = s.native

        def native(gs, obj, ctx, name, args, frame, line):
            if obj is j:
                if name.lower() == 'setactive':
                    j.active = args[0]
                    return
                if name.lower() == 'isactive':
                    return j.active
            return (yield from original(gs, obj, ctx, name, args, frame, line))

        def snapshot():
            return (list(s.quests['TLM_MQ01'].done), dict(s.player.inventory),
                    owner.vars['inquirystate'], j.running, j.active, j.completed,
                    dict(j.displayed), dict(j.completed_objectives))

        s.native = native
        p.to_the_ambush()
        p.press('Dunmore', {'DunmoreHold': ['leave']}, ['dunmore_talk', 'walk_away_from_dunmore'])
        p.wait(95, 'evade_timer')
        p.to_town()
        offer = 'TLM_MSG_SayInquiryOfferDead'
        p.press('Pritchard', {'PritchardCase': [0], 'DebriefEvaded': [0]},
                ['pritchard_handover', 'debrief_admit', 'pritchard_handoff'], boxes={offer: [1]})
        self.assertEqual(owner.vars['inquirystate'], 1)
        self.assertFalse(j.running or j.active)
        for answer in (1, 0):
            before = snapshot()
            hint = self.read(p, 'GuideMercy')
            self.assertIn("Talk to Pritchard again", hint)
            self.assertIn("Choose 'I'll ask Ada.'", hint)
            self.assertIn("clipboards on the supply crate", hint)
            for place in ('GuideRoad', 'GuideWreck'):
                self.assertNotIn("I'll ask Ada.", self.read(p, place))
            self.assertEqual(before, snapshot())
            p.press('Pritchard', boxes={offer: [answer]})
        self.assertTrue(j.running and j.active and j.displayed[10] and not j.displayed[20])
        before = snapshot()
        hint = self.read(p, 'GuideMercy')
        self.assertIn('ask Ada Pike', hint)
        self.assertNotIn("I'll ask Ada.", hint)
        self.assertEqual(before, snapshot())
        self.assertFalse([line for line in s.papyrus_log if line.startswith('error')])

if __name__ == '__main__':
    unittest.main()
