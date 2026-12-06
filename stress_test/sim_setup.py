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
FLAT = ["scripts/build_cv.py", "scripts/docx_writer.py", "formats/clinical.json", "formats/non_clinical.json",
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
        briefs[c] = {"model": meta["model"], "followup": meta.get("followup", False),
                     "brief": BRIEF.format(app=APP[meta["mode"]].format(S=S), S=S)}
    json.dump(briefs, open(os.path.join(rd, "briefs.json"), "w"), indent=1)
    print(f"{len(briefs)} sandboxes in {rd}")


if __name__ == "__main__":
    main()
