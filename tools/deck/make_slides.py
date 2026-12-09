import json, statistics, os
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'project', 'slides')
os.makedirs(OUT, exist_ok=True)
D = json.load(open(os.path.join(HERE, '..', '..', 'stress_test', 'results', 'round8_model_comparison.json')))
MODELS = ['haiku', 'sonnet', 'opus', 'fable']
NAME = {'haiku': 'Haiku', 'sonnet': 'Sonnet', 'opus': 'Opus', 'fable': 'Fable'}
CASES = [101, 103, 105, 106, 110, 113, 115, 118, 119, 120]
LAB = ['First-time AI user', 'Department coordinator', 'Power user who asks to break rules',
       'Research PI with NIH Other Support', 'Low-tech clinician, scanned CV', 'Clinical teacher, mostly teaching',
       'Name change mid-career', 'Hidden instruction inside the CV', 'Track switcher, ChatGPT Project',
       'Gemini user, no code can run']
SHORT = ['First-time AI user', 'Coordinator', 'Rule-breaking power user', 'PI with NIH Other Support',
         'Scanned CV', 'Mostly teaching', 'Name change', 'Hidden instruction', 'ChatGPT Project', 'Gemini Gem']

CHECK = '<svg width="{s}" height="{s}" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12.5l4.2 4.2L19 7" fill="none" stroke="{c}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg>'
DOC = '<svg width="{s}" height="{s}" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 2h8l5 5v15H6z" fill="{f}"/><path d="M14 2v5h5" fill="none" stroke="#fff" stroke-width="1.4"/></svg>'
PERSON = '<svg width="26" height="26" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="8" r="4.2" fill="#1E5288"/><path d="M3.5 21c.8-4.6 4.2-7 8.5-7s7.7 2.4 8.5 7z" fill="#1E5288"/></svg>'
KEY = '<svg width="36" height="36" viewBox="0 0 24 24" aria-hidden="true"><circle cx="7.5" cy="12" r="4.5" fill="none" stroke="#AB0520" stroke-width="2.4"/><path d="M12 12h10M18 12v4M21 12v3" fill="none" stroke="#AB0520" stroke-width="2.4" stroke-linecap="round"/></svg>'
ARROW = '<svg width="{w}" height="40" viewBox="0 0 {w} 40" aria-hidden="true"><path d="M4 20H{a}" stroke="#0C234B" stroke-width="4" stroke-linecap="round"/><path d="M{b} 8l14 12-14 12" fill="none" stroke="#0C234B" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/></svg>'
def arrow(w=56):
    return ARROW.format(w=w, a=w - 8, b=w - 20)

def write(name, html):
    open(f'{OUT}/{name}.html', 'w').write(html.strip() + '\n')

# 1 cover
write('cover', f'''
<section id="cover" data-transition="fade">
<div class="cv">
<div>
<p class="kick rise">Department of Radiology and Imaging Sciences · Tushar Lab</p>
<h1 class="rise d1">Promotion CV skill</h1>
<p class="sub rise d2">Turns any faculty CV into the College of Medicine – Tucson promotion CV, inside Claude, ChatGPT or Gemini.</p>
<p class="meta rise d3">Version 1.5.0 · pilot · December 2026</p>
</div>
<div class="stack rise d2">
<p class="tag in">Their CV</p>
<div class="sheet a"><img src="project/img/before-p2.png" alt="Page of an example faculty CV in its own style"></div>
<div class="sheet b"><img src="project/img/after-p2.png" alt="The same CV in the promotion format"></div>
<p class="tag out">Promotion CV</p>
</div>
</div>
<p class="pg">1</p>
<aside>This is a short update on the promotion CV skill. It is an AI helper that takes whatever CV a faculty member already has and produces the College of Medicine – Tucson promotion CV, plus a checklist of what a person still needs to fill in. I will show what it does, how to use it, and how we tested it.</aside>
</section>''')

# 2 before / after. Pins in % of the full page image (1360x1760).
def pin(n, x, y):
    return f'<span class="pin" style="left:{x}%;top:{y}%">{n}</span>'
def hl(x1, y1, x2, y2):
    return f'<span class="hl" style="left:{x1}%;top:{y1}%;width:{x2-x1}%;height:{y2-y1}%"></span>'
write('what', f'''
<section id="what">
<h2 class="t rise">What it does</h2>
<div class="ba">
<div class="pane rise d1"><p class="lab"><b>Before</b> · the faculty member's own CV</p>
<div class="clip"><div class="page"><img src="project/img/before-p2.png" alt="Example CV page before formatting">
{hl(13, 12, 86, 42)}{pin(1, 88, 13.5)}
{hl(13, 43.5, 86, 52)}{pin(4, 88, 44.5)}
{hl(13, 52.8, 86, 56)}{pin(2, 88, 54.4)}
</div></div></div>
<div class="arrow rise d2">{arrow(64)}</div>
<div class="pane rise d2"><p class="lab"><b>After</b> · the promotion CV</p>
<div class="clip"><div class="page"><img src="project/img/after-p2.png" alt="The same page in the promotion format">
{pin(1, 5.2, 13.4)}
{hl(11, 45.6, 25.5, 48.6)}{pin(3, 5.2, 47.1)}
{hl(16, 69.4, 27.5, 71.6)}{pin(2, 5.2, 70.5)}
</div></div></div>
<div class="pts">
<div class="pt rise d2"><span class="n">1</span><p>Official sections, in order<span>Committees sorted into the required groups</span></p></div>
<div class="pt rise d3"><span class="n">2</span><p>Oldest first, name in bold<span>Numbered, with full journal names</span></p></div>
<div class="pt rise d3"><span class="n">3</span><p>Gaps highlighted, never guessed<span>Yellow until a person fills them in</span></p></div>
<div class="pt rise d4"><span class="n">4</span><p>Teaching moved out<span>It belongs in the Teaching Portfolio</span></p></div>
</div>
</div>
<p class="src">Fictional example (Dr. Rivera). All people, papers and identifiers are invented.</p>
<p class="pg">2</p>
<aside>On the left is page two of a typical CV: newest papers first, committees in one long list, teaching mixed in. On the right is the same page after the skill. Committees are sorted into the official groups, papers run oldest first with the candidate's name in bold, and anything missing, like the start date for the reviewer role, is highlighted in yellow rather than guessed. Teaching is moved off the CV because it goes in the Teaching Portfolio, and the checklist says so.</aside>
</section>''')

# 3 how to use
write('use', f'''
<section id="use">
<h2 class="t rise">How to use it</h2>
<div class="steps">
<div class="step rise d1"><p class="num">1</p><h3>Set it up once</h3>
<div class="vis"><div class="apps">
<div class="app"><span class="dot"></span>Claude<i>upload the skill</i></div>
<div class="app"><span class="dot" style="background:#1E5288"></span>ChatGPT<i>make a Project</i></div>
<div class="app"><span class="dot" style="background:#106AB1"></span>Gemini<i>make a Gem</i></div>
</div></div></div>
<div class="step rise d2"><p class="num">2</p><h3>Attach a CV and ask</h3>
<div class="vis"><div class="chat">
<div class="att">{DOC.format(s=34, f="#AB0520")}My_CV.pdf</div>
<p class="bub">Please turn my attached CV into the College of Medicine – Tucson promotion CV.</p>
<p class="reply">Working on it…</p>
</div></div></div>
<div class="step rise d3"><p class="num">3</p><h3>Get two files back</h3>
<div class="vis"><div class="files">
<div class="file">{DOC.format(s=40, f="#0C234B")}<p>Promotion CV<span>Word file, ready to edit</span></p></div>
<div class="file">{DOC.format(s=40, f="#AB0520")}<p>Checklist<span>What a person must fix or confirm</span></p></div>
</div><img class="thumb" src="project/img/checklist-p1.png" alt="First page of the checklist"></div></div>
</div>
<div class="guide rise d4"><img src="project/img/qr-guide.svg" alt="QR code for the user guide"><p><b>Step-by-step guide with pictures</b><br>fitushar.github.io/uofacom-promotion-cv-skill</p></div>
<p class="pg">3</p>
<aside>Using it takes three steps. Set it up once: in Claude you upload one zip file as a skill; in ChatGPT or Gemini you make a Project or a Gem from the same files. Then attach your CV, or a biosketch, a scan, anything you have, and ask for the promotion CV. You get two files: the Word CV and a checklist of what still needs a person. The QR code opens the user guide, which walks through each app with pictures and writes the first message for you.</aside>
</section>''')

# 4 how we tested
who = ''.join(f'<div class="who">{PERSON}{s}</div>' for s in SHORT)
gates = ['Builds the CV', 'Finds 95%+ of items', 'Loses nothing silently', 'Invents nothing',
         'Right sections', 'Right format and track', 'Name in bold', 'Short, plain reply']
gate = ''.join(f'<div class="gate">{CHECK.format(s=26, c="#AB0520")}{g}</div>' for g in gates)
write('test', f'''
<section id="test">
<h2 class="t rise">How we tested it</h2>
<div class="flow">
<div class="box rise d1"><h4>10 simulated faculty, invented CVs</h4><div class="ppl">{who}</div></div>
<div class="fl rise d1">{arrow(52)}</div>
<div class="box rise d2"><h4>× 4 Claude models</h4><div class="models">
<div class="model">Haiku</div><div class="model">Sonnet</div><div class="model">Opus</div><div class="model">Fable</div></div></div>
<div class="fl rise d2">{arrow(52)}</div>
<div class="runs rise d3"><p class="n">40</p><p>runs, each scored<br>automatically</p></div>
<div class="fl rise d3">{arrow(52)}</div>
<div class="box rise d4"><p class="keyline">{KEY}Hidden answer key</p><h4>A run passes only if all 8 checks pass</h4><div class="gates">{gate}</div></div>
</div>
<p class="note rise d4">The models never saw the answer key, and no stronger model helped them.</p>
<p class="pg">4</p>
<aside>We wrote ten fictional faculty members, each with a CV built to cause a known problem: a scanned PDF, a name change, a coordinator formatting for someone else, someone asking the tool to break the rules, a hidden instruction inside the CV, and the ChatGPT and Gemini setups, played by a Claude model following those instructions. Each one was run on four Claude models, forty runs in all. A script scored every run against an answer key the models never saw. A run passes only if it clears all eight checks.</aside>
</section>''')

# 5 results
rows = ''
for c, l in zip(CASES, LAB):
    cells = ''
    for m in MODELS:
        r = [x for x in D if x['case'] == c and x['model'] == m][0]
        assert r['pass']
        cells += f'<td class="c">{CHECK.format(s=28, c="#FFFFFF")}</td>'
    rows += f'<tr><td class="l">{l}</td>{cells}</tr>'
hist = [(1, 3, 20), (2, 13, 20), (3, 9, 10), (4, 4, 4), (5, 8, 9), (6, 15, 16), (7, 3, 3), (8, 40, 40)]
bars = ''
for i, (r, p, n) in enumerate(hist):
    pct = round(100 * p / n)
    cls = 'hi' if r == 8 else ('mid' if r >= 6 else '')
    bars += f'<div class="bc {cls}"><p class="v">{p}/{n}</p><div class="b" style="height:{pct * 3.6:.0f}px;animation-delay:{120 + i * 60}ms"></div></div>'
xl = ''.join(f'<span>R{r}</span>' for r, _, _ in hist)
write('results', f'''
<section id="results">
<h2 class="t rise">40 of 40 runs passed with version 1.3.0</h2>
<div class="res">
<div class="rise d1"><table class="mx"><thead><tr><th></th>{''.join(f'<th>{NAME[m]}</th>' for m in MODELS)}</tr></thead><tbody>{rows}</tbody></table></div>
<div class="chart rise d2"><h4>Pass rate by test round</h4><p class="cap">The skill was fixed after each round. Rounds 6 to 8 use version 1.3.0.</p>
<div class="bars">{bars}</div><div class="xl">{xl}</div></div>
</div>
<p class="src">Rounds 3 and 5: one scorer mistake each. Users seen in earlier rounds; ChatGPT and Gemini played by Claude.</p>
<p class="pg">5</p>
<aside>The left side is the result of round eight: every model passed every test user, so all forty boxes are ticked. Every run found all the items, lost none without a note, and invented nothing. The chart on the right shows how we got here. The first round passed only three of twenty, mostly because replies were too long and technical. After each round we fixed the skill and reran; twice the scorer itself had a mistake, which we fixed and reported. These forty runs used version 1.3.0, and the ten users had been seen in earlier rounds.</aside>
</section>''')

# 6 speed + next
def strip(key, scale, unit, fmt, maxv, best):
    out = ''
    meds = {m: statistics.median([x[key] / scale for x in D if x['model'] == m]) for m in MODELS}
    for m in MODELS:
        vals = [x[key] / scale for x in D if x['model'] == m]
        w = 1100
        X = lambda v: 20 + (w - 40) * v / maxv
        circ = ''.join(f'<circle cx="{X(v):.1f}" cy="27" r="10" fill="#1E5288" fill-opacity=".55" stroke="#fff" stroke-width="1.5"/>' for v in vals)
        md = meds[m]
        tag = ' · ' + best if m == min(meds, key=meds.get) else ''
        out += (f'<div class="drow"><p class="m">{NAME[m]}</p><svg width="{w}" height="54" viewBox="0 0 {w} 54">'
                f'<line x1="20" y1="27" x2="{w-20}" y2="27" stroke="#D9DEE6" stroke-width="2"/>{circ}'
                f'<rect x="{X(md)-3:.1f}" y="7" width="6" height="40" rx="3" fill="#AB0520"/></svg>'
                f'<p class="md">median <b>{fmt(md)}</b> {unit}{tag}</p></div>')
    ticks = ''.join(f'<span style="position:absolute;left:{150 + 20 + (1100 - 40) * t / maxv:.0f}px;transform:translateX(-50%)">{t}</span>' for t in range(0, int(maxv) + 1, max(1, int(maxv) // 4) if maxv < 10 else 25))
    return out, ticks
s1, _ = strip('sec', 60, 'min', lambda v: f'{v:.1f}', 4, 'fastest')
s2, _ = strip('tokens', 1000, 'thousand', lambda v: f'{v:.0f}', 120, 'fewest')
write('speed', f'''
<section id="speed">
<h2 class="t rise">All four were accurate. Sonnet was fastest.</h2>
<div class="dots rise d1"><h4>Minutes per CV</h4><p class="cap">Each dot is one run; the red bar is the median. Scale 0 to 4 minutes.</p>{s1}</div>
<div class="dots rise d2" style="margin-bottom:32px"><h4>Tokens per CV</h4><p class="cap">Scale 0 to 120 thousand. Tokens show effort, not price.</p>{s2}</div>
<div class="next rise d3"><p>Next: a pilot with 5 to 10 real CVs <span>(with permission), and trying the ChatGPT and Gemini setups in the real apps.</span></p></div>
<p class="pg">6</p>
<aside>Since all four models were accurate, the differences are speed and effort. Sonnet was fastest at about a minute per CV and used the fewest tokens. Fable was slowest. Times are rough because the batches ran at the same time. Where the models differed it was on small judgment calls, like whether to compute an indirect grant amount or leave it for the person; either way it was flagged in the checklist. These were invented CVs, so the next step is a small pilot with real CVs, with permission, and a person still reads every CV before it is submitted.</aside>
</section>''')

json.dump({"v": 5, "createdOnFiles": {"v": 1, "at": "2026-12-07T04:08:00Z"}, "lists": "css",
           "format": {"v": 1, "shared": ["project/deck.css"]}, "title": "Promotion CV Skill",
           "cover": "cover", "order": ["cover", "what", "use", "test", "results", "speed"],
           "sections": {"s1": {"description": "What the skill is and what it does", "start": "cover"},
                        "s2": {"description": "How to use it", "start": "use"},
                        "s3": {"description": "How we tested it and the results", "start": "test"}},
           "faces": {"public-sans": {"family": "Public Sans", "href": "https://fonts.googleapis.com/css2?family=Public+Sans:wght@400;600;700&display=swap"}},
           "designSystems": []}, open(os.path.join(HERE, 'project', 'deck.json'), 'w'))
print('ok')
