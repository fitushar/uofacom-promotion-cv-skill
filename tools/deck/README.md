# Slide deck source

`python3 make_slides.py` writes the slides into `project/slides/`. `preview.py` renders them to PNG and
`Promotion_CV_Skill_deck.pdf` with Playwright (run it in the `mcr.microsoft.com/playwright/python` image with
this folder mounted at `/d` and an output folder at `/out`). Copy the PDF to `docs/promotion-cv-skill-slides.pdf`.
The test results slide uses round 8 (version 1.3.0); keep that label if the results are not rerun.
