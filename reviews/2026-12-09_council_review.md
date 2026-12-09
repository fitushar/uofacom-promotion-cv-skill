# Expert council review of uofacom-promotion-cv 1.4.7 and the web app (2026-12-09)

Five independent reviewers, each Claude Opus 5.5 at maximum effort, read-only, no access to real CVs:
1. Skill-authoring auditor (Anthropic "Skill authoring best practices" and "Agent Skills overview")
2. Academic promotions expert (the five official UA and COM-Tucson rule documents, all fetched and parsed)
3. Senior Python engineer (unit tests, packaging, fuzzing, citation logic, privacy)
4. UX and chat-app specialist (three user personas, SKILL.md vs PROJECT_INSTRUCTIONS drift, web app)
5. Evaluation methodologist (stress-test design, scorer audit with planted errors, claims audit)

The chair reproduced every finding marked "verified" below on fictional data or by reading the code.
Full reviewer reports (verbatim) and repro scripts: `reviews/2026-12-09_council/` (untracked; this repo is public).

"Seen" = observed in a real or saved run or in shipped text; "possible" = reproduced on planted input, not yet observed in a run.

## Verdict

A good skill for a supervised pilot, not yet for unsupervised use. The architecture is right
(the AI reads, deterministic stdlib scripts apply the rules), rule fidelity is high on what matters
most (headings, order, time in rank, both signed statements word for word), and testing is unusually
candid. The weaknesses are failure modes the current tests cannot see: items can leave the Word CV
silently, a few rules are wrong or missing, the web app has drifted from the skill, and public claims
go beyond the evidence.

| Reviewer | Score or verdict |
|---|---|
| Skill-authoring guidelines | 7.4 of 10 (strong: degrees of freedom, scripts, workflow, anti-patterns; weaker: description/triggering, conciseness, rule drift) |
| Promotions rules | High fidelity; 3 high findings (collaborators, et al., track names) |
| Code | Careful core; 2 high findings (silent drops, invalid XML characters) |
| UX | Claude.ai path suits non-technical users; checklist too long; Word edits lost on rebuild; web app drift |
| Evaluation | Builder well tested; headline numbers overstated; scorer blind to dates, roles, author order, Word content |

## Must fix before a pilot on new real CVs (P0)

| # | Problem | Where | Verified by chair | Seen or possible |
|---|---|---|---|---|
| 1 | Items dropped silently from the Word CV when status/type is not an exact string ("in press", "Accepted", "active", "completed", "keynote", "poster"). Completeness check, count table and scorer all count cv.json, so none notice. Fix: render-or-report invariant, normalize synonyms, visible fallback + must fix. | build_cv.py:900-901, 947-955, 1086, 1228-1229 | Yes ("in press" paper and "active" grant vanished) | Possible (no such values in 78 saved runs) |
| 2 | Control characters (soft line break, form feed) make document.xml invalid while the build reports success. Fix: strip non-XML-1.0 characters in docx_writer. | docx_writer.py:60, 171, 222 | Yes (build says success; document.xml fails to parse) | Possible (synthetic inputs are clean; real PDFs and Word files carry these characters) |
| 3 | A missing end date prints as "present" (invents a fact). Fix: missing = unknown + must fix; only null/"present" = ongoing. | build_cv.py:37, 72-78, 110-117 | Yes | Seen: real Faculty B run 2 printed 7 training-era jobs as "20xx – present" after the cut-off dropped their end dates |
| 4 | "et al." passes unflagged and can become a collaborator row "al, et". Fix: must fix "full author list needed"; skip in collaborators and bolding. | cv_schema.md:96-97; build_cv.py:1154-1158 | Yes (unflagged; fake row present in saved round 8 Fable run 101, which the scorer passed) | Seen |
| 5 | Collaborator list omits abstract and talk co-authors (required: "abstracts" within 60 months) while its note claims completeness. | build_cv.py:1145-1170, 1185-1186 | Yes | Seen (structural: every CV with recent abstracts) |
| 6 | Wrong clinical track names: "Clinician Educator" is in none of the five documents; "Clinical Series" never named; "educator tracks" routed to non-clinical. | clinical.json:3; SKILL.md:77-78; user-guide.html:234 | Yes | Seen (shipped text) |
| 7 | Presentation-type rule conflict: SKILL.md and PROJECT_INSTRUCTIONS say "abstract" means submitted, cv_schema says abstracts get type abstract (38 abstracts flipped between runs on a real CV). | SKILL.md:107-109; PI:20; cv_schema.md:103, 214 | Yes | Seen (38 abstracts flipped on a real CV) |
| 8 | Citation check side effects: "Radiology. X" journals lose "Radiology"; co-authors sharing the candidate's surname become name variants (bolded, removed from collaborators); group authors mangled ("NLST Research Team" to "Team NR"); journal not a match criterion (a "Reply" matched another journal's "Reply"). | check_citations.py:156, 171, 120-143, 261-299, 272-273, 359 | Yes ("Radiology" strip) | Possible (depends on the journals; this department publishes in Radiology family journals) |
| 9 | Web app drift: picks citation targets by the old pre-1.4.6 rule; drops repeated Word lines over 40 characters before the AI reads them; no self-repair turn; "tell the user" notices (hidden instructions, refused requests) have nowhere to go. | uofacom-cv-web/py/webcv.py:212-215, 78; app.js:229-238; webcv.py:33-35 | Yes (W1, W2 in code) | Seen in live code; reviewers differ on the 40-character filter (UX high, engineer low to medium) |
| 10 | Public claims beyond the evidence: "scans are fine" (no image scan tested), "same in every chat app", "ChatGPT"/"Gemini" runs were Claude role-play, 40 of 40 was v1.3.0 on reused cases shown under a 1.4.7 cover, "scorer frozen" contradicted by the same README, "fresh set used once" reused in 8 rounds, "independent reviewers" were AI. | README.md, stress_test/README.md:26-27 vs 178, make_cases.py:906, slides, user guide | Yes (frozen claim, rank_start not a gate) | Seen (the 1.4.7 slide cover set this session put the v1.3.0 40 of 40 under a 1.4.7 label) |

## Next (P1)

- Description: third person plus a "use when" clause; scope rule for non-Tucson colleges (COM-Phoenix would get the Tucson format today).
- One rule everywhere: send corrections in the chat, hand-edit Word last (every rebuild overwrites Word edits).
- Checklist as a to-do list: group by who can answer, merge repeats, no field names, count only items needing an answer, plain builder messages.
- Scorer upgrade (new version, old rounds kept): recall on the Word CV, rank start and out-of-window items as gates, identifiers tied to their item, dates, roles, author order, downgrades, duplicates, collaborators; a long held-out case and a real image scan.
- Domain: clinical time-limit question surfaced; % credit and PI-name check for non-clinical grants; grant month check; unfunded grants not under "Pending" on clinical CVs; guidelines_summary.md corrections (supervisors, textbooks, 2026-12-09 rulings); publication numbering order confirmed with the office.
- Trim SKILL.md about a fifth (move the no-Python block to a reference, drop schema restatements), with a suite rerun after each move.
- Real-app pilot: Claude.ai, ChatGPT (GPT models) and Gemini, 10 to 15 new consented CVs, failure-finding design (plan in the evaluation report).

## Done notably well (all reviewers)

- Fragile work in code, judgment with the model; `decide()` alone changes citations; authoritative sources only; every change listed old to new with a link.
- Signed statements verbatim and tested; headings and service date style exact; time-limit logic correct on the hard cases; every exclusion listed.
- Conservative defaults: empty co-PIs = unknown, "no collaborators" needs confirmation, internal funding uncategorized with a must fix, case reports behind a switch.
- Stdlib only, works flat-uploaded, byte-reproducible packaging checked in CI, 83 unit tests pass.
- Hand-over rules (one round of questions, no code words, never "ready") and privacy of lookups verified in code.
- Testing candor: raw failures kept, a harmful wording change reverted on evidence.
