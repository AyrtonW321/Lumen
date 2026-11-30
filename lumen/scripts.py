"""Call scripts: editable templates with {placeholders}, filled per lead, optionally personalized by Claude."""
import importlib.util
import os
import re
from datetime import date, datetime

from .config import AI_MODEL, INCENTIVES, OUTCOMES
from .timeutil import stamp

NAME_MAX, BODY_MAX = 60, 5000
HISTORY_CALLS = 8  # latest calls sent to the AI, so the prompt stays small

DEFAULTS = [
    ("Pitch", """Hi {first_name}, this is {caller} calling from {brand}.

We help businesses like {company} cut their energy bills with {products}, and a large part of the cost is often covered by {incentive}.

I'm not trying to sell you anything today. I'd like to set up a free, 20-minute energy audit so we can show you exactly what {company} qualifies for.

Would early next week or later this week work better for you?"""),
    ("Reschedule", """Hi {first_name}, it's {caller} from {brand}.

I'm calling about the energy audit we had booked for {company} on {appt}. No problem at all that the time doesn't work anymore.

What day is better for you? I can do a morning or an afternoon, in person or online, whichever is easier."""),
    ("Follow-up", """Hi {first_name}, it's {caller} from {brand} following up.

Last time we spoke, {last_note}. I wanted to check back in, since {incentive} can change and I don't want {company} to miss out.

Do you have a few minutes now, or is there a better time this week to set up the free audit?"""),
    ("Meeting reminder", """Hi {first_name}, it's {caller} from {brand}.

Just a quick reminder about your energy audit for {company} on {appt}. It takes about 20 minutes, and we'll go over {products} and the {incentive} you may qualify for.

Does that time still work for you?"""),
]

PLACEHOLDER = re.compile(r"\{(\w+)\}")
PRODUCT_WORDS = {"Solar": "solar", "Lighting": "LED lighting", "BESS": "battery storage", "EV Charging": "EV charging"}


def _seed(conn):
    if conn.execute("SELECT 1 FROM settings WHERE key = 'scripts_seeded'").fetchone():
        return
    with conn:
        for i, (name, body) in enumerate(DEFAULTS):
            conn.execute("INSERT OR IGNORE INTO scripts (name, body, sort_order, updated_at) VALUES (?, ?, ?, ?)",
                         (name, body, i, stamp(datetime.now())))
        conn.execute("INSERT INTO settings (key, value) VALUES ('scripts_seeded', '1')")


def list_scripts(conn):
    """All templates. The defaults are added once, so deleting or editing them sticks."""
    _seed(conn)
    return [dict(r) for r in conn.execute("SELECT id, name, body FROM scripts ORDER BY sort_order, id")]


def save_script(conn, name, body, id=None):
    name, body = (name or "").strip(), (body or "").strip()
    if not name or len(name) > NAME_MAX:
        raise ValueError(f"script needs a name of 1-{NAME_MAX} characters")
    if not body or len(body) > BODY_MAX:
        raise ValueError(f"script text must be 1-{BODY_MAX} characters")
    with conn:
        if id is None:
            order = conn.execute("SELECT COALESCE(MAX(sort_order), -1) + 1 FROM scripts").fetchone()[0]
            return conn.execute("INSERT INTO scripts (name, body, sort_order, updated_at) VALUES (?, ?, ?, ?)",
                                (name, body, order, stamp(datetime.now()))).lastrowid
        if conn.execute("UPDATE scripts SET name = ?, body = ?, updated_at = ? WHERE id = ?",
                        (name, body, stamp(datetime.now()), id)).rowcount == 0:
            raise ValueError("unknown script")
        return id


def delete_script(conn, id):
    with conn:
        conn.execute("DELETE FROM scripts WHERE id = ?", (id,))


def _when(value, with_time):
    if not value:
        return None
    t = datetime.fromisoformat(value)
    text = f"{t:%A, %B} {t.day}"
    return f"{text} at {t:%I:%M %p}".replace(" at 0", " at ") if with_time and "T" in value else text


def _join(words):
    return " and ".join(filter(None, [", ".join(words[:-1]), words[-1]])) if words else ""


def fields(lead, contact=None, caller=None):
    """Placeholder values for one lead. Missing values fall back to wording that still reads naturally."""
    c = contact or {}
    products = [p for p in (lead.get("products") or "").split(",") if p]
    # Only notes from calls where someone answered; "Left VM" would read as a conversation.
    notes = [a["note"] for a in sorted(lead.get("activities", []), key=lambda a: a["timestamp"])
             if a.get("note") and OUTCOMES.get(a["outcome"], {}).get("human")]
    name = c.get("name")
    return {
        "company": lead["name"],
        "contact": name or "there",
        "first_name": name.split()[0] if name else "there",
        "title": c.get("title") or "",
        "caller": caller or "[your name]",
        "brand": lead["brand"],
        "products": _join([PRODUCT_WORDS.get(p, p) for p in products]) or "energy upgrades",
        "incentive": INCENTIVES.get(lead["brand"], "utility incentives"),
        "appt": _when(lead.get("appt_at"), True) or "[meeting time]",
        "callback": _when((lead.get("callback_at") or "").split("T")[0], False) or "[callback date]",
        "last_note": notes[-1][0].lower() + notes[-1][1:] if notes else "you said it might be a better time later",
    }


def render(body, lead, contact=None, caller=None):
    """Fills known {placeholders}. Unknown ones stay visible so a typo is easy to spot."""
    values = fields(lead, contact, caller)
    return PLACEHOLDER.sub(lambda m: values.get(m.group(1), m.group(0)), body)


def ai_available():
    return bool(os.environ.get("ANTHROPIC_API_KEY")) and importlib.util.find_spec("anthropic") is not None


SYSTEM = """You adapt cold-call scripts for a sales rep who books free energy audits for businesses.
Rewrite the script so it sounds natural and convincing for this specific lead, using what happened on past calls.
Rules:
- Keep the script's purpose, order and rough length. Keep it spoken, short sentences, no headings.
- Use only facts from the lead details and call history below. Never invent rebate amounts, dates, names or past conversations.
- Only mention incentives named in the script or lead details. Save on Energy exists only in Ontario; never claim it unless the lead details show the business is in Ontario, and never for JWL (Chicago) or Exceledy (Texas) leads.
- If a past call raised a concern, address it briefly and honestly.
- Reply with the script text only."""


def _history(lead):
    names = {c["id"]: c["name"] for c in lead.get("contacts", [])}
    acts = sorted(lead.get("activities", []), key=lambda a: a["timestamp"])[-HISTORY_CALLS:]
    lines = [f"- {a['timestamp'][:10]} {OUTCOMES.get(a['outcome'], {}).get('label', a['outcome'])}"
             + (f" with {names[a['contact_id']]}" if a.get("contact_id") in names else "")
             + (f": {a['note']}" if a.get("note") else "") for a in acts]
    return "\n".join(lines) or "- No calls yet"


def personalize(lead, text, contact=None, client=None):
    """Asks Claude to tailor an already filled script. Sends this lead's details and latest call notes to Anthropic."""
    if client is None:
        import anthropic
        client = anthropic.Anthropic()
    traits = [t["name"] + (f" ({t['note']})" if t.get("note") else "") for t in lead.get("traits", [])]
    for c in lead.get("contacts", []):
        traits += [f"{c['name']}: {t['name']}" for t in c.get("traits", [])]
    prompt = f"""Lead: {lead['name']} ({lead['brand']}, {INCENTIVES.get(lead['brand'], 'utility incentives')})
Products: {lead.get('products') or 'not set'}
Facility size: {lead.get('facility_size') or 'unknown'}
Address: {lead.get('address') or 'unknown'}
List: {lead.get('list_name') or 'unknown'}
Speaking with: {(contact or {}).get('name') or 'unknown'}, {(contact or {}).get('title') or 'title unknown'}
Notes on people and company: {'; '.join(traits) or 'none'}
Today: {date.today().isoformat()}

Call history, oldest first:
{_history(lead)}

Script to adapt:
{text}"""
    response = client.beta.messages.create(
        model=AI_MODEL, max_tokens=16000, system=SYSTEM,
        betas=["server-side-fallback-2026-07-01"], fallbacks="default",
        messages=[{"role": "user", "content": prompt}])
    if response.stop_reason == "refusal":
        raise ValueError("Claude declined to rewrite this script")
    out = "".join(b.text for b in response.content if b.type == "text").strip()
    if not out:
        raise ValueError("Claude returned no script")
    return out
