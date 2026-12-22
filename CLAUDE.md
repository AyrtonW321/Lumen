# Haneco Call Logger and Lead Scoring Tool: Project Brief

Prepared for Claude Code. This file documents the project background, every concern and open question raised, and the proposed build plan (October 19, 2026).

**How to use this file:** the app is built (`lumen/` and `web/`). The "Decisions" entries in Section 9 and after Section 11 record what was built. Sections 6 to 8 are the original plan. When a Section 9 question without an answer blocks a decision, ask Ayrton.

---

## Table of Contents

1. Project Summary
2. Background: Ayrton, Haneco, and the Current Workflow
3 to 5. Planning Background (moved to `docs/private/planning-background.md`)
6. Concerns and Risks
7. Proposed System Design
8. Phased Build Plan and Tasks
9. Open Questions
10. Constraints and Rules for Claude Code
11. Glossary

---

## 1. Project Summary

**Goal:** a tool that lets Ayrton log cold calls faster than clicking through spreadsheet dropdowns, writes the results to the spreadsheet, and grades every lead (called or not) so he knows which leads deserve his time, how often to call and follow up on each one, and which leads tend to end in voicemail.

**Why it exists:** MyPhoner's three statuses (winner, loser, call back) hide why calls fail. Five of six real outcomes are logged as "call back." The spreadsheet tracker requires manual clicks for every call. Ayrton wants both faster logging and smarter prioritization to raise meetings booked per day.

**Core ideas Ayrton proposed:**
1. A logger: input lead/call info quickly, have it land in the spreadsheet.
2. A scoring model ("neural network or AI") trained on logged leads that grades each lead as worth pursuing or not.
3. Outputs to the spreadsheet or another app: which leads to prioritize, how often to call and follow up, which leads usually go to voicemail.
4. Use the entire MyPhoner dataset: several Ontario lists, a couple of Chicago lists, lists for other Canadian provinces, and two follow-up lists (Chicago and Canada, about 150 leads each), not only his own 600 calls.

**Current recommended direction (from the conversation):**
- Build the fast logger first. Clean data matters more than model choice.
- No neural network at current data volume. Use interpretable models (beta-binomial rates, penalized logistic regression).
- Biggest AI win: use an LLM to read historical free-text MyPhoner comments and tag each with an outcome code, contact role, and objection. This converts messy history into labeled training data.
- Score every lead on two axes: **Value** (how much the customer is worth) and **Ease** (how likely to book). Priority = Value × Ease.
- Treat Ontario and Chicago as different markets.
- Quickest win: rank the two follow-up lists (~300 leads with comment history) with simple rules before any model exists.

---

## 2. Background: Ayrton, Haneco, and the Current Workflow

### Ayrton
- Ayrton Wong, University of Waterloo, Applied Mathematics (concentration: Scientific Computing and Machine Learning). Previous academic term 2A.
- Fall 2026 co-op: Sales Representative / Energy Specialist at Haneco Lighting Canada Inc., 215 Shields Court, Unit 3, Markham, ON.
- Supervisor: Angela (Office Assistant), works closely with the team day to day.
- Team: two co-op students (Ayrton and one colleague) and two supervisors.

### Haneco and the sales motion
- Haneco Lighting Canada is the North American arm of a multinational LED lighting manufacturer (expanded from South Australia).
- Outreach team phones businesses to book **preliminary meetings** for **LED and solar energy audits**. The audit shows a business which rebates it may qualify for under Ontario's **Save on Energy** program (run by the IESO).
- The outreach role ends once a meeting is booked. Others handle the rest of the sales process.
- Role also includes: finding new contacts inside target companies, keeping a follow-up list, and calling back past clients who missed or declined earlier appointments.
- Markets: Ontario, other Canadian provinces, and Chicago.

### Current tools
- **MyPhoner** (dialer/CRM). Every call gets one status plus a free-text comment:
  - **Winner:** a preliminary meeting was booked.
  - **Loser:** company already has lighting, EV, and solar solutions. This is the only use of the loser status.
  - **Call back:** every other outcome (voicemail, gatekeeper, wrong person, decline, real interest).
- Comment histories for a single company get long because several people at one company are often called. They are hard to scan.
- Ayrton was told MyPhoner **cannot export** logs. The research found this is probably a permissions issue (see Section 5).
- **Daily lead tracker spreadsheet** and **follow-up list spreadsheet**, kept alongside MyPhoner. Ayrton manually clicks dropdown options for each call. Platform (Google Sheets vs Excel) is **unknown**.

### Call volume
- About 30 calls per day, about 150 per week, five working days.

---

## 3 to 5. Planning Background (moved)

The PD11 report, conversation history and research brief are in `docs/private/planning-background.md`, with their section numbers unchanged. Read it only when a task needs the PD11 baseline, success criteria or research sources. It is gitignored, so other worktrees and clones do not have it; ask Ayrton if it is missing. Never commit it or copy its contents into tracked files.

Section 5.8 stays here because its rules still apply:

### 5.8 Privacy and workplace
- **PIPEDA** s. 4.01 excludes business contact information used solely to communicate with someone about their employment. Names, titles, work numbers used to call prospects are largely out of scope.
- Free-text notes about individuals, or use beyond contacting them, can fall outside the exemption. Keep notes business-focused.
- **CRTC:** National Do Not Call List rules do not apply to calls to businesses, but Telemarketing Rules still apply, the company must be registered, and it must honor its **internal** do-not-call list. Add a DNC outcome code.
- **Employer approval required.** Leads, outcomes, and any model trained on them are Haneco's confidential data. Build in a company-owned Google or Microsoft account, not personal Gmail. Never copy lead data to personal devices or public GitHub. Get written sign-off describing what will be built. Pitch it as a team asset (pooled team data is the only route to Phase 3).
- **Work term report:** anonymize company names; ask the co-op office and employer about confidentiality before including internal figures.
- Not legal advice. Confirm obligations with Haneco.

---

## 6. Concerns and Risks

| # | Concern | Why it matters | Mitigation |
|---|---|---|---|
| 1 | **Small labeled dataset** (600 calls, 37 meetings for Ayrton alone) | Neural networks and complex models overfit | Interpretable models; pull team-wide history; LLM-tag old comments to create labels |
| 2 | **Voicemail is the real bottleneck** (~77%) | Faster logging alone gives modest gains | Timestamp everything; optimize call timing and retries |
| 3 | **Logging time savings unmeasured** | Payoff estimate (~20 min/day) is a guess | Ayrton times himself on several calls |
| 4 | **Data belongs to Haneco** | Using it in personal tools without approval is a workplace and confidentiality problem | Written approval from Angela; company-owned accounts; no data in personal Gmail, devices, or public repos |
| 5 | **Privacy / telemarketing rules** | PIPEDA scope, CRTC registration, internal DNC list | Business-focused notes; DNC code; confirm with Haneco |
| 6 | **MyPhoner "cannot export"** | Blocks bulk analysis | Docs show API, webhooks, list export; likely a permissions issue. Request API key or export |
| 7 | **Scoring vs learning confusion** | More lists add leads to grade, not training labels | Count historical calls with outcomes across all lists and reps |
| 8 | **Chicago vs Ontario** | Different incentive programs (Save on Energy vs ComEd), pitch, and odds | Region as a feature, or separate models |
| 9 | **Feedback loop / selective labels** | Low-scored leads never get called, so the model never learns it was wrong | 10–15% exploration; log score and explore flag at call time; never delete leads by score |
| 10 | **Leakage** | Outcome-derived fields inflate model accuracy | Only pre-call information as features |
| 11 | **Label quality from LLM tagging** | Wrong tags poison the model | Hand-check a sample of tagged comments; measure agreement before trusting |
| 12 | **Historical selection bias** | Past calls weren't random; lists were chosen and ordered by people | Note it; use exploration going forward |
| 13 | **Non-stationarity** | IESO programs change (Retrofit changes June 30, 2026) | Monthly refits; weight recent data |
| 14 | **Weak benchmark evidence** | Vendor stats use inconsistent definitions | Trust own data after a few weeks |
| 15 | **PD11 numbers are estimates** | Only 37 meetings is a hard count | Replace with counted values once tagging/logging runs |
| 16 | **MyPhoner duplicate entry** | Logger plus MyPhoner means two systems | Clipboard comment generation now; webhooks/API sync later |

---

## 7. Proposed System Design

This is a starting design. Platform choices depend on Section 9 answers.

### 7.1 Components
1. **Call Logger (UI):** keyboard-driven form. One key for outcome, one for role, one for objection, optional note. Writes a call row, updates the company row, generates a tagged MyPhoner comment and copies it to the clipboard.
2. **Data Store:** the existing spreadsheet (Google Sheets or Excel), extended with structured tabs. No outside server unless approved.
3. **MyPhoner Importer:** pulls lists, leads, and call history (with comments) via API or CSV/Excel export.
4. **Comment Tagger (LLM):** reads historical free-text comments and outputs structured fields (outcome code, role reached, objection, callback date, gatekeeper gave name yes/no). Includes a human review step on a sample.
5. **Follow-Up Ranker (rules):** ranks follow-up list leads with deterministic rules (Section 7.5). No model needed.
6. **Scoring Engine (Python, later):** Value score, Ease score (Model A answer, Model B booking), Priority. Writes scores back to the sheet.
7. **Cadence Engine:** retry heuristic now, Thompson sampling over time blocks later. Outputs next best call slot per lead.
8. **Weekly Report:** rates from PD11 Section 3.4 (contact rate, relevant-contact rate, meeting rate, identification failure rate), answer rate by hour block, booking rate by segment.

### 7.2 Data model (proposed)

**`companies`** (one row per company)
| Field | Type | Notes |
|---|---|---|
| company_id | string | Stable key (MyPhoner lead/company ID if available) |
| company_name | string | |
| list_name | string | Source list (lead source feature) |
| market | enum | Ontario, Other Canada, Chicago |
| region / LDC | string | For IESO regional adders |
| facility_type | enum | warehouse, manufacturing, retail, office, multi-unit residential, agricultural/greenhouse, other, unknown |
| employee_band | enum | ≤50, 51–200, 200+, unknown |
| ownership | enum | owner-occupied, leased, unknown |
| lighting_status | enum | fluorescent, HID, mixed, LED, unknown |
| solar_fit | enum | yes, no, unknown |
| decision_maker_identified | bool | |
| last_outcome | enum | Outcome code |
| last_call_at | datetime | |
| attempts | int | |
| next_retry_date | date | |
| value_score | float | |
| ease_score | float | |
| priority | float | |
| disqualified | bool | e.g., already LED/solar (MyPhoner loser) |
| dnc | bool | Internal do-not-call |

**`contacts`** (one row per person at a company)
| Field | Notes |
|---|---|
| contact_id, company_id | |
| name, title | Business contact info only |
| role | owner, facility/plant manager, operations, office admin, other |
| phone, line_type | switchboard vs direct dial |
| status | active, left company, wrong person |

**`calls`** (one row per call)
| Field | Notes |
|---|---|
| call_id, company_id, contact_id | |
| timestamp | Auto |
| weekday, hour_block | Auto-derived |
| attempt_number | Auto-derived per company |
| days_since_last_attempt | Auto-derived |
| outcome | VM, GK, WP, NI, INT, BKD, BAD, DNC |
| role_reached | |
| objection | already upgraded, leases, no budget, bad timing, not decision-maker, other |
| voicemail_left | bool |
| callback_date | |
| gatekeeper_gave_name | bool |
| note | Optional free text, business-focused only |
| caller | Ayrton or colleague |
| score_at_call_time | For feedback-loop tracking |
| explore_flag | True if picked by random exploration |
| source | logger, myphoner_import, llm_tagged |
| tag_confidence | For LLM-tagged rows |

### 7.3 Outcome codes (locked)
PD11 codes: VM, GK, WP, NI, INT, BKD. The app's codes and their PD11 mapping are in `OUTCOMES` in `lumen/config.py`. Precedence: furthest point reached. Do not add codes without a mapping.

### 7.4 Scores
- **Value:** points from facility_type, employee_band, lighting_status, solar_fit, ownership. Start rule-based; Ayrton and Angela should set weights.
- **Ease:** start with beta-binomial segment rates (prior from PD11 baseline). Later: Model A (answer) × P(relevant | answered) × Model B (book | relevant).
- **Priority = Value × Ease.**
- Disqualified and DNC leads are excluded, not scored low.

### 7.5 Follow-up ranking rules (Phase 1 proof of concept)
1. INT with callback date due or past due
2. GK where a name or direct line was obtained
3. NI where enough time has passed to retry (threshold to be set; e.g., 60–90 days, unconfirmed)
4. Repeated VM (4+) with no human contact → flag for new number/contact, not another dial
Within each tier, sort by Value score, then by days since last attempt.

### 7.6 Cadence defaults
Rotate time blocks after each VM; 1–3 business days between attempts; voicemail on attempts 1 and 3 only; cap about 6 attempts; flag 4+ consecutive VMs.

### 7.7 Market handling
`market` is a required field. Either include it as a model feature or train separate Ease models per market. Chicago value scoring must not use Save on Energy assumptions.

---

## 8. Phased Build Plan and Tasks

### Phase 0: Prerequisites (Ayrton, not code)
- [ ] Written approval from Angela/Haneco describing the tool and data use
- [ ] Find out spreadsheet platform and get a screenshot of current columns/dropdowns
- [ ] Ask for MyPhoner personal API key or full list exports (with comments) for all lists, especially the two follow-up lists
- [ ] Find out how much history exists: total calls across all lists and reps, date range
- [ ] Time current logging per call on several calls
- [ ] Confirm work computer permissions (installs, scripts)
- [ ] Confirm whether the colleague will use the tool

### Phase 1: Proof of concept on one follow-up list
**Input:** one exported follow-up list with comments (about 150 leads).
1. Write a parser for the MyPhoner export format.
2. Build the LLM comment tagger. Output structured fields per comment with confidence.
3. Hand-review a random sample (e.g., 30 comments). Report agreement rate.
4. Apply follow-up ranking rules (Section 7.5).
5. Output a ranked list back to a sheet/CSV.
**Done when:** Ayrton can call down the ranked list, and tag agreement on the sample is acceptable to him.

### Phase 2: Fast logger
1. Build the logger on the confirmed platform (Apps Script sidebar for Google Sheets, or Office Scripts / local page for Excel).
2. Hotkeys for outcome, role, objection; auto timestamp, weekday, hour block, attempt number.
3. Write call row, update company row, compute next retry date.
4. Generate tagged MyPhoner comment and copy to clipboard.
**Done when:** logging takes under 10 seconds per call and every PD11 success criterion is met.

### Phase 3: Full history import and baseline
1. Import all lists and all call history via API or exports.
2. Run the comment tagger over all history; spot-check by market.
3. Build the weekly report (PD11 rates, answer rate by hour block, booking rate by segment, by market).
4. Replace PD11 estimates with counted values.

### Phase 4: Scoring
1. Value score (rules, weights agreed with Ayrton/Angela).
2. Ease via beta-binomial segment rates.
3. If enough labeled outcomes exist: Model A and Model B (ridge logistic regression, 3–6 predictors, company-grouped repeated CV, Brier, calibration, AUC with CI, must beat base rate).
4. Write scores and next best slot back to the sheet.
5. Exploration: 10–15% random lower-scored leads; log score_at_call_time and explore_flag.

### Phase 5: Cadence optimization and evaluation
1. Thompson sampling over time blocks for re-attempts.
2. A/B test: alternate days with and without score ordering; compare meetings per dial.
3. Monthly refit.

### Phase 6 (only if data supports it)
Gradient boosting vs logistic regression under identical validation. Neural networks only with thousands of events.

---

## 9. Open Questions

| # | Question | Blocks |
|---|---|---|
| 1 | Is the lead tracker Google Sheets, Excel online (OneDrive/SharePoint), or local Excel? | Platform for logger and data store |
| 2 | What columns and dropdown options exist in the tracker and follow-up lists? | Data model mapping |
| 3 | Can Ayrton install software on the work computer, or browser only? Can scripts be added to the sheet? | Logger implementation |
| 4 | Just Ayrton, or the co-op colleague too? | Multi-user design, caller field |
| 5 | Has Haneco/Angela approved the tool and data use, in writing? | Everything |
| 6 | Can Ayrton get a MyPhoner API key or full exports with comments? | Importer, history, tagger |
| 7 | How many calls with outcomes exist in MyPhoner across all lists, reps, and terms? How far back? | Model choice and phase timing |
| 8 | How long does logging currently take per call? | Payoff measurement |
| 9 | Which LLM/API is approved for tagging comments, and can company data be sent to it? | Comment tagger |
| 10 | What retry wait should apply after NI? | Follow-up rules |
| 11 | Value score weights: which facility types and sizes are worth most to Haneco? | Value score |
| 12 | What does the Chicago pitch and incentive structure look like? | Chicago scoring |
| 13 | What fields does a MyPhoner export actually contain? | Parser |

### Answers so far (October 19, 2026)
- **Q1:** Tracker is Google Sheets. Ayrton wants a separate app or website to enter lead info. It either tracks leads itself or pushes them into Sheets.
- **Q3:** Can install software on the work computer.
- **Q5:** Not approved yet. Use synthetic data only until written approval.
- **Q6:** Unknown. Ayrton will ask for an API key or list export.

### Decisions (October 19, 2026)
- **External app:** Lumen is a local web app (`lumen/` Python package + `web/` UI). It tracks leads itself (SQLite) and syncs to Google Sheets when possible.
- **Brands replace markets:** Haneco (Canada), JWL (Chicago), Exceledy (Texas, coming later).
- **Products:** Solar, Lighting, BESS. Set per lead, multi-select.
- **Lists:** each lead is either "new" (MyPhoner list) or "follow-up" (Ayrton's follow-up list).
- **Outcome codes, expanded with a mapping** (supersedes 7.3): VM; RCP = GK; WP; EREQ (requested email) and BUSY (interested, busy) = INT; EMAILED (an action, not a call); NI; BKD; HAS = MyPhoner loser; BAD; DNC.
- **Contacts:** several per lead, with name and job title. Voicemail streaks are tracked per contact.
- **Advice:** rule-based next steps in `advice()` (find another contact, go through reception, prefers email, offer times).
- **Model:** Ayrton wants to learn PyTorch. `lumen/model.py` uses PyTorch with `HIDDEN = 0` (logistic regression as a one-layer net), so scores stay explainable on small data. A hidden layer is one constant away. Training teaches from every call (features before the call predict whether it went well) plus Good/Poor labels (3× weight). Holdout is grouped by lead, and the sidebar reports whether the model beats the base rate.

### Decisions (October 20, 2026)
Built from [docs/PLAN.md](docs/PLAN.md).
- **Lists:** `leads.source` is one of `new` (Leads), `follow-up`, `winner`, `loser`. Only Leads and Follow-ups are open, ranked and due.
- **Auto-moves:** BKD moves a lead to Winners, and HAS moves it to Losers. BAD and DNC close the lead but stay in their list. Moving back to Leads or Follow-ups clears `closed`.
- **Migration:** `MIGRATIONS` in `lumen/db.py` adds new columns to older databases on start without touching existing rows.
- **Contacts:** added `ext` and `phone_type` (direct / mobile / business). The lead's main phone counts as Business.
- **Appointment text:** `appointment_text()` builds calendar-invite text and skips empty lines. There is no heading.
- **Training:** Winners without a manual label count as good examples (3x). Losers add no label.
- **No browser autofill** on any input.

---

## 10. Constraints and Rules for Claude Code

- **Never commit real lead data** (company names, contacts, phone numbers, comments) to any repository. Use synthetic sample data for development and tests. Add data folders to `.gitignore`.
- **No secrets in code.** MyPhoner API keys and LLM keys go in environment variables or the platform's secret store.
- **Company-owned accounts only** for deployed tools and data storage.
- **Local SQLite (`data/*.db`) holds made-up leads only** until Ayrton confirms Haneco's written approval (Section 9, Q5). Until then, real lead data stays in Haneco's existing spreadsheets and MyPhoner.
- **Respect MyPhoner rate limits:** 60 requests/minute, 300 per 5 minutes.
- **Only pre-call information as model features** (no leakage).
- **Always log score_at_call_time and explore_flag** once scoring is live.
- **DNC and disqualified leads are excluded**, never just scored low.
- **Outcome codes** are the keys of `OUTCOMES` in `lumen/config.py`. Do not add or rename one without a mapping to the PD11 codes.
- **Interpretable models first.** No neural networks unless data volume justifies it and validation shows a clear win.
- **Every model must beat the base-rate baseline** under company-grouped cross-validation, or it does not ship.
- **Ask Ayrton** when a Section 9 question blocks a decision. Do not guess platform, fields, or weights.
- Code style preferences from Ayrton (apply where relevant): keep comments minimal and only where needed; be explicit about steps; no skipped steps without explanation.

---

## 11. Glossary

- **MyPhoner:** the dialer/CRM Haneco uses. Statuses: winner, loser, call back.
- **Winner:** meeting booked. **Loser:** company already has lighting, EV, and solar solutions. **Call back:** everything else.
- **VM / GK / WP / NI / INT / BKD:** outcome codes from PD11 (voicemail, gatekeeper, wrong person, not interested, interested, booked). **BAD:** bad number. **DNC:** do not call.
- **Relevant contact:** a person able to discuss an energy audit (NI, INT, or BKD).
- **Identification failure:** GK or WP.
- **Save on Energy:** Ontario energy-efficiency incentive program run by the IESO.
- **IESO:** Independent Electricity System Operator (Ontario).
- **ComEd:** Chicago-area utility with its own incentive programs.
- **Beta-binomial:** Bayesian method for estimating a rate from small counts by shrinking toward an overall prior.
- **Ridge (L2) logistic regression:** logistic regression with a penalty that limits overfitting.
- **Thompson sampling:** method that picks options (e.g., call time blocks) by sampling from each option's estimated success distribution, balancing exploration and exploitation.
- **Brier score:** mean squared error of predicted probabilities; lower is better.
- **Calibration:** whether predicted probabilities match observed rates.
- **Selective labels / feedback loop:** a model only learns from leads it chose to call, so it never sees whether skipped leads were good.
- **Leakage:** using information in features that would not be known before the call.
- **Value × Ease:** priority formula; Value = customer worth, Ease = likelihood of booking.

### Decisions (refactor)
- Split `lumen.py` into the `lumen/` package (config, db, leads, contacts, activities, advice, features, appointment, sheets, server) and `index.html` into `web/` (css + ES modules). Behavior unchanged. Run with `python -m lumen`; tests are `unittest` in `tests/`.
- UI is TypeScript (strict) + Tailwind CSS v4, built with Vite into `web/dist`, which Python serves. Tests: `unittest` for Python, Vitest (with a jsdom smoke test) for the UI. Needs Node 20+ to build only; running needs `web/dist`.

### Decisions (November 24, 2026)
- **Callbacks dropdown:** bell in the top bar. Lists leads with `leads.callback_at` (set only when a call is logged with a callback date, optional `HH:MM`) or `expecting_call` = 1. Sections: Expecting call, Overdue, Today, Upcoming (7 days). Badge counts the first three. Retry dates from outcome rules are not callbacks. Logging the next call clears both fields.
- **Expecting their call:** checkbox on the Callback outcome. While set, the next logged call records `activities.called_back` (1/0). Two or more 0s give the "Doesn't call back" badge.
- **Traits:** `traits` table, on a contact (`contact_id`) or the company (`contact_id` NULL), with optional note. Presets in `lumen/config.py`; custom traits are one-off unless saved for reuse (`global` = 1). Typing a known name reuses its spelling.
- **Automatic badges** (`lumen/traits.py` `badges()`): Responsive, Hard to reach, Doesn't call back. Calculated, not stored, not synced.
- **Traits are not model features** yet: they are added after calls and would leak. `created_at` is stored so they can be used point-in-time later.
- **Sheets:** new "Lumen Traits" tab.
- **Skeleton UI:** grey pulsing boxes (`web/src/skeleton.css`). List skeleton is in `index.html` so it shows on the first frame; lead panel skeleton appears only after 150 ms. Load failures show a message with Retry (startup Retry reloads the page). Pulse stops under reduced motion.
- **Main contact:** `leads.main_contact_id` pins one (pin button on a contact card; click again to unpin). Otherwise `main_contact()` picks a decision-maker (status or trait), else the top contact that is not reception or wrong person. Shown under the company in the lead directory and searchable.

### Decisions (November 25, 2026)
- **Demo data:** `python -m lumen.seed` builds `data/demo.db` with 100 made-up leads (every list, outcome and callback state). `Lumen Demo.bat` opens Lumen on it (`LUMEN_DB`, `LUMEN_MODEL`). The seed refuses `data/lumen.db`.
- **Call scripts:** `scripts` table of editable templates, seeded once (Pitch, Reschedule, Follow-up, Meeting reminder; `settings.scripts_seeded` stops deleted defaults coming back). Placeholders `{first_name} {contact} {title} {company} {caller} {brand} {products} {incentive} {appt} {callback} {last_note}`; unknown ones stay visible. `{incentive}` comes from `config.INCENTIVES` per brand, worded so no brand claims Save on Energy (Ontario only). The filled script is edited per call and never saved. Fills in the main contact; Start over uses the picked contact.
- **AI personalization:** optional. Needs `ANTHROPIC_API_KEY` and the `anthropic` package, otherwise the button is hidden. Sends the lead details, traits and the last 8 call notes to Claude (`config.AI_MODEL`) with server-side refusal fallback. Use demo data only until Haneco approves sending lead data (Section 9, Q5 and Q9).
