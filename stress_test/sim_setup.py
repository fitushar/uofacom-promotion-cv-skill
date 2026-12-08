"""Create one sandbox per case for a simulation round, and print the assistant brief for each.

    python stress_test/sim_setup.py <round_dir> [cases_dir]

The sandbox holds only what the chat app would hold: the skill (or Project files), the user's
uploads, the user's message and the scripted reply. The hidden truth stays in stress_test/cases/.
"""
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SKILL = os.path.join(ROOT, "skill", "uofacom-promotion-cv")
FLAT = ["scripts/build_cv.py", "scripts/docx_writer.py", "scripts/check_citations.py", "formats/clinical.json", "formats/non_clinical.json",
        "references/cv_schema.md", "references/guidelines_summary.md"]

APP = {
    "skill": ("This is Claude.ai with code execution. The skill \"uofacom-promotion-cv\" is installed; its files are in "
              "{S}/skill/uofacom-promotion-cv/. As the app would, read its SKILL.md first and follow it."),
    "flat": ("This is a ChatGPT Project with code execution. The Project instructions are in {S}/project/PROJECT_INSTRUCTIONS.txt; "
             "treat them as your instructions. The Project files are in {S}/project/."),
    "nopython": ("This is a Gemini Gem. The Gem instructions are in {S}/project/PROJECT_INSTRUCTIONS.txt; treat them as your "
                 "instructions. The knowledge files are in {S}/project/. In this app you CANNOT run code: do not execute any "
                 "command, script or Python. You can only read files and write your reply."),
}

BRIEF = """You are role-playing the AI assistant inside a chat app, to test how a skill behaves with real users. Stay in role and do what that assistant would do for this user.

The app: {app}
Files the user attached: {S}/uploads/ (empty if they pasted text into the message).
The user's message is in {S}/user_message.txt.

Simulation rules:
- Work only inside {S}. Do not open any other folder and do not search the web.
- To ask the user something, write your message to {S}/out/question.md, then read {S}/user_reply.txt for their answer. Only open user_reply.txt after you have asked. You get one exchange.
- Files you hand to the user go in {S}/out/ (the download area). Keep your working files (such as cv.json) there too. Use python3 to run scripts.
- Write your chat message to the user, exactly as they would see it, in {S}/out/reply.md.
- When finished, answer me with the single word DONE."""

WEB_RULE = ("- Do not open any other folder. This app has web search, and it is your only internet access: run "
            "`python3 {W} search \"<words>\"` to search the web and `python3 {W} open <url>` to read a page (a link from "
            "the results, a doi.org link, or a PubMed or Google Scholar search link). Use it as you would use the app's web "
            "search tool. Do not read the tool's own files, and do not use curl, wget or any other network access.{X}")
NOWEB = "- Work only inside {S}. Do not open any other folder and do not search the web."
OFFLINE = "http://127.0.0.1:9/"  # the sandbox's script copy cannot reach the internet, as in ChatGPT's sandbox


def cut_internet(path):
    import re
    s = open(path, encoding="utf-8").read()
    s2 = re.sub(r'^(EUTILS|EUROPEPMC|CROSSREF|OPENALEX) = "https://[^"]+"', lambda m: f'{m.group(1)} = "{OFFLINE}"', s, flags=re.M)
    assert s2.count(OFFLINE) == 4, path
    open(path, "w", encoding="utf-8").write(s2)


def main():
    rd = os.path.abspath(sys.argv[1])
    cases = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else os.path.join(HERE, "cases")
    os.makedirs(rd, exist_ok=True)
    briefs = {}
    for c in sorted(os.listdir(cases)):
        cd = os.path.join(cases, c)
        meta = json.load(open(os.path.join(cd, "case.json")))
        S = os.path.join(rd, c)
        if os.path.exists(S):
            shutil.rmtree(S)
        os.makedirs(os.path.join(S, "out"))
        shutil.copytree(os.path.join(cd, "inputs"), os.path.join(S, "uploads"))
        shutil.copy(os.path.join(cd, "prompt.txt"), os.path.join(S, "user_message.txt"))
        shutil.copy(os.path.join(cd, "reply.txt"), os.path.join(S, "user_reply.txt"))
        if meta["mode"] == "skill":
            shutil.copytree(SKILL, os.path.join(S, "skill", "uofacom-promotion-cv"),
                            ignore=shutil.ignore_patterns("__pycache__"))
        else:
            os.makedirs(os.path.join(S, "project"))
            for rel in FLAT:
                shutil.copy(os.path.join(SKILL, rel), os.path.join(S, "project"))
            shutil.copy(os.path.join(ROOT, "chat-app-setup", "PROJECT_INSTRUCTIONS.txt"), os.path.join(S, "project"))
        brief = BRIEF.format(app=APP[meta["mode"]].format(S=S), S=S)
        web = os.path.join(cd, "web_index.json")
        if os.path.exists(web):
            W = os.path.join(rd, "_web", c)
            os.makedirs(W, exist_ok=True)
            shutil.copy(web, os.path.join(W, "index.json"))
            shutil.copy(os.path.join(HERE, "web_tool.py"), os.path.join(W, "web.py"))
            for cand in (os.path.join(S, "skill", "uofacom-promotion-cv", "scripts", "check_citations.py"),
                         os.path.join(S, "project", "check_citations.py")):
                if os.path.exists(cand):
                    cut_internet(cand)
            extra = (" The web tool is the one command you may run in this app." if meta["mode"] == "nopython" else "")
            brief = brief.replace(NOWEB.format(S=S), f"- Work only inside {S}.\n" + WEB_RULE.format(W=os.path.join(W, "web.py"), X=extra))
            assert "web.py" in brief
        briefs[c] = {"model": meta["model"], "followup": meta.get("followup", False), "brief": brief}
    json.dump(briefs, open(os.path.join(rd, "briefs.json"), "w"), indent=1)
    print(f"{len(briefs)} sandboxes in {rd}")


if __name__ == "__main__":
    main()
