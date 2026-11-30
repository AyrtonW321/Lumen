from types import SimpleNamespace

from lumen.activities import log_activity
from lumen.contacts import add_contact
from lumen.leads import add_lead, lead_detail, update_lead
from lumen.scripts import delete_script, list_scripts, personalize, render, save_script
from lumen.traits import add_trait
from tests.base import T0, DbTestCase


class FakeClient:
    def __init__(self, text="Tailored script", stop="end_turn"):
        self.calls = []
        reply = SimpleNamespace(stop_reason=stop, content=[SimpleNamespace(type="text", text=text)])
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=lambda **kw: self.calls.append(kw) or reply))


class ScriptTests(DbTestCase):
    def setUp(self):
        super().setUp()
        self.lead = add_lead(self.conn, "Test Plastics Co", "Haneco", ["Solar", "BESS", "EV Charging"], now=T0)
        self.amy = add_contact(self.conn, self.lead, "Amy Test", title="Owner", now=T0)

    def detail(self):
        return lead_detail(self.conn, self.lead)

    def test_defaults_seed_once_and_edits_stick(self):
        names = [s["name"] for s in list_scripts(self.conn)]
        self.assertEqual(names, ["Pitch", "Reschedule", "Follow-up", "Meeting reminder"])
        for s in list_scripts(self.conn):
            delete_script(self.conn, s["id"])
        self.assertEqual(list_scripts(self.conn), [])  # deleted defaults do not come back

    def test_save_creates_updates_and_validates(self):
        sid = save_script(self.conn, "Voicemail", "Hi {first_name}")
        save_script(self.conn, "Voicemail drop", "Hi {first_name}, call me", id=sid)
        self.assertIn({"id": sid, "name": "Voicemail drop", "body": "Hi {first_name}, call me"}, list_scripts(self.conn))
        self.assertRejects(lambda **kw: save_script(self.conn, **kw),
                           dict(name="", body="x"), dict(name="x", body=" "), dict(name="x", body="y", id=999))

    def test_render_fills_placeholders_and_keeps_unknown(self):
        update_lead(self.conn, self.lead, appt_at="2026-10-21T14:00")
        lead = self.detail()
        text = render("{first_name} {contact} at {company}: {products}, {incentive}, {appt}, {caller}, {oops}",
                      lead, lead["contacts"][0], "Ayrton")
        self.assertEqual(text, "Amy Amy Test at Test Plastics Co: solar, battery storage and EV charging, "
                               "provincial and utility energy rebates, Wednesday, October 21 at 2:00 PM, Ayrton, {oops}")

    def test_render_fallbacks_and_chicago_skips_save_on_energy(self):
        other = add_lead(self.conn, "Test Chicago Co", "JWL", now=T0)
        text = render("{first_name}|{caller}|{appt}|{products}|{incentive}|{last_note}", lead_detail(self.conn, other))
        self.assertEqual(text, "there|[your name]|[meeting time]|energy upgrades|utility incentives like ComEd's|"
                               "you said it might be a better time later")

    def test_render_uses_latest_spoken_note(self):
        log_activity(self.conn, self.lead, "VM", self.amy, "Left VM", now=T0)
        self.assertEqual(render("{last_note}", self.detail()), "you said it might be a better time later")
        log_activity(self.conn, self.lead, "BUSY", self.amy, "Busy this week, call Thursday", now=T0.replace(day=20))
        log_activity(self.conn, self.lead, "VM", self.amy, "No answer", now=T0.replace(day=21))
        self.assertEqual(render("{last_note}", self.detail()), "busy this week, call Thursday")

    def test_personalize_sends_history_and_brand_rules(self):
        log_activity(self.conn, self.lead, "NI", self.amy, "Worried about install downtime", now=T0)
        add_trait(self.conn, self.lead, "Has concerns", self.amy, note="downtime")
        lead = self.detail()
        client = FakeClient()
        self.assertEqual(personalize(lead, "Hi Amy", lead["contacts"][0], client), "Tailored script")
        sent = client.calls[0]
        prompt = sent["messages"][0]["content"]
        self.assertIn("Worried about install downtime", prompt)
        self.assertIn("Amy Test: Has concerns", prompt)
        self.assertIn("never for JWL", sent["system"])
        self.assertEqual(sent["model"], "claude-opus-5-5")

    def test_personalize_refusal_raises(self):
        with self.assertRaises(ValueError):
            personalize(self.detail(), "Hi", client=FakeClient(stop="refusal"))
