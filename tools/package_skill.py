"""Build the downloadable ZIPs in dist/ and regenerate templates and example outputs.

    python tools/package_skill.py

- dist/uofacom-promotion-cv.zip : skill folder (upload to Claude / ChatGPT skills)
- dist/chat-app-files.zip     : the same files flat, for ChatGPT Projects / Gemini Gems

Output is reproducible: SOURCE_DATE_EPOCH is set from rules_last_checked in the format
files, so rebuilding without changes gives byte-identical files.
"""
import datetime
import json
import os
import re
import subprocess
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "skill", "uofacom-promotion-cv")
DIST = os.path.join(ROOT, "dist")
BUILD = os.path.join(SKILL, "scripts", "build_cv.py")
FLAT = ["scripts/build_cv.py", "scripts/docx_writer.py", "scripts/check_citations.py", "formats/clinical.json",
        "formats/non_clinical.json", "references/cv_schema.md", "references/guidelines_summary.md"]


def build_epoch():
    """Rules date at noon UTC, so example outputs and ZIPs only change when content does."""
    dates = [json.load(open(os.path.join(SKILL, "formats", f), encoding="utf-8"))["rules_last_checked"]
             for f in ("clinical.json", "non_clinical.json")]
    d = datetime.datetime.strptime(max(dates), "%Y-%m-%d").replace(hour=12, tzinfo=datetime.timezone.utc)
    return int(d.timestamp())


def add(z, src, arcname, stamp):
    info = zipfile.ZipInfo(arcname, date_time=stamp)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0o644 << 16
    with open(src, "rb") as f:
        z.writestr(info, f.read())


def check_skill_md():
    text = open(os.path.join(SKILL, "SKILL.md"), encoding="utf-8").read()
    m = re.search(r"^---\n(.*?)\n---", text, re.S)
    assert m, "SKILL.md needs YAML frontmatter"
    fm = dict(line.split(":", 1) for line in m.group(1).splitlines() if ":" in line)
    name, desc = fm["name"].strip(), fm["description"].strip()
    assert re.fullmatch(r"[a-z0-9-]{1,64}", name), name
    assert len(desc) <= 200, f"description is {len(desc)} chars; Claude.ai allows 200"
    print(f"SKILL.md ok: name={name}, description={len(desc)} chars")


def main():
    check_skill_md()
    os.makedirs(DIST, exist_ok=True)
    epoch = build_epoch()
    env = dict(os.environ, SOURCE_DATE_EPOCH=str(epoch))
    stamp = datetime.datetime.fromtimestamp(epoch, datetime.timezone.utc).timetuple()[:6]
    for fmt in ("clinical", "non_clinical"):
        subprocess.run([sys.executable, BUILD, "--template", fmt, "--out", os.path.join(ROOT, "templates")], check=True, env=env)
    for name in ("rivera", "natarajan"):
        subprocess.run([sys.executable, BUILD, os.path.join(ROOT, "examples", "extracted", f"{name}.json"),
                        "--out", os.path.join(ROOT, "examples", "output")], check=True, env=env)

    skill_zip = os.path.join(DIST, "uofacom-promotion-cv.zip")
    with zipfile.ZipFile(skill_zip, "w", zipfile.ZIP_DEFLATED) as z:
        for folder, dirs, files in sorted(os.walk(SKILL)):
            dirs.sort()
            if "__pycache__" in folder:
                continue
            for f in sorted(files):
                if f.endswith(".pyc"):
                    continue
                full = os.path.join(folder, f)
                add(z, full, "uofacom-promotion-cv/" + os.path.relpath(full, SKILL).replace(os.sep, "/"), stamp)
    flat_zip = os.path.join(DIST, "chat-app-files.zip")
    with zipfile.ZipFile(flat_zip, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in FLAT:
            add(z, os.path.join(SKILL, rel), os.path.basename(rel), stamp)
        add(z, os.path.join(ROOT, "chat-app-setup", "PROJECT_INSTRUCTIONS.txt"), "PROJECT_INSTRUCTIONS.txt", stamp)
    print("Wrote", skill_zip, "and", flat_zip)


if __name__ == "__main__":
    main()
