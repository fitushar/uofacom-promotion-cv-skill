# Setting it up in your chat app

Pick the app you already use. Each setup is done once. After that, you upload your CV
and type something like *"Format my CV for my promotion dossier."*

Download the two ready-made ZIP files from the [`dist/`](../dist) folder:
- `uofacom-promotion-cv.zip`: the skill (Claude, ChatGPT Business/Enterprise/Edu)
- `chat-app-files.zip`: the same files unzipped flat, for ChatGPT Projects and Gemini Gems

> **Privacy:** CVs contain personal information. Use an AI account the university
> approves for this kind of data (check UA guidance). Nothing in this tool sends your
> CV anywhere except the chat app you choose.

---

## Claude (claude.ai or the Claude desktop app): all plans, including Free

1. Turn on **Settings → Capabilities → Code execution and file creation**.
   (Team and Enterprise: your organization owner enables Skills first.)
2. Go to **Customize → Skills**, click **Upload skill** and choose `uofacom-promotion-cv.zip`.
3. Start a new chat, attach your CV and write: *Format my CV for the COM–Tucson promotion dossier.*

Team and Enterprise owners can provision the skill for the whole organization, so
every faculty member gets it without uploading anything.

---

## ChatGPT

**Business, Enterprise, Healthcare or Edu plans (skills available):**
1. In the sidebar, open **Plugins → Skills → Add → Upload from your computer**, and choose `uofacom-promotion-cv.zip`.
2. Start a chat, attach your CV and ask for the promotion-dossier CV.

**Free or Plus plans (no skill upload), using a Project:**
1. Create a new **Project** named, for example, "Promotion CV".
2. Unzip `chat-app-files.zip` and add the six files (everything except PROJECT_INSTRUCTIONS.txt) to the Project's files.
3. Paste the contents of [`PROJECT_INSTRUCTIONS.txt`](PROJECT_INSTRUCTIONS.txt) into the Project's instructions.
4. In a chat inside the Project, attach your CV and ask for the promotion-dossier CV.

(A custom GPT works the same way: instructions plus the six files as Knowledge, with
Code Interpreter turned on.)

---

## Gemini

1. Create a **Gem**. Paste [`PROJECT_INSTRUCTIONS.txt`](PROJECT_INSTRUCTIONS.txt) as its instructions.
2. Add four files from `chat-app-files.zip` as knowledge: `clinical.json`, `non_clinical.json`,
   `cv_schema.md` and `guidelines_summary.md`. Skip the two `.py` files; a Gem can't run them
   and may refuse to upload them.
3. Attach your CV and ask for the promotion-dossier CV.

A Gem can't make a Word file, so it writes the formatted CV as text in its reply, with
[MISSING: ...] wherever something is missing. Paste that text into the blank template in
[`templates/`](../templates), then search the document for "[MISSING".

---

## Testing status

All three setups were tested with simulated users (fictional CVs, scored against a hidden
answer key; see [stress_test/README.md](../stress_test/README.md)). Simulated runs are not the
same as the real apps, so please report what happens when you try them.

| App | Status |
|---|---|
| Claude (skill) | Tested in simulation; script and examples covered by unit tests |
| ChatGPT (Project) | Tested in simulation with the flat files and Project instructions |
| Gemini (Gem, no code) | Tested in simulation: CV comes back as text in the reply |
| Real apps | Not yet tried by a pilot user. Please report what happens. |
