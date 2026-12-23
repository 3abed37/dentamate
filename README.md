# DentaMate

**A study assistant for dental students. It answers from your own lecture and
shows the page number.**

**Open the app: https://dentamate.streamlit.app** (no login needed)

If the app is asleep, press the wake-up button and wait a moment. To try it
without a PDF, press "No PDF? Try the sample lecture".

![The first screen of DentaMate](docs/images/home.png)

CS100x project, MSA University, December 2026.

## The problem

A dental student needs a study assistant that answers only from their own lecture
and shows the page number, because general AI tools can invent answers that are
hard to check.

## What it does

- **Ask:** answers questions in English or Arabic, only from the uploaded lecture,
  with the page and the original text. If the lecture does not cover the question,
  the app says so and does not guess.
- **Hard terms:** explains them in simple Egyptian Arabic.
- **Quiz:** makes 3 to 10 questions and shows which pages to review.
- **Checklist:** turns a procedure into steps to tick and download.
- **Language and theme:** the whole site works in English and Arabic, in light and
  dark mode.

| An answer with its page | A quiz question |
|---|---|
| ![Answer](docs/images/answer.png) | ![Quiz](docs/images/quiz.png) |
| **A procedure checklist** | **Arabic site in dark mode** |
| ![Checklist](docs/images/checklist.png) | ![Arabic site](docs/images/arabic_dark.png) |

> Study aid only. Not a substitute for your instructor or clinical judgment.

## Team

| Member | Part |
|--------|------|
| Abdalla Hamada Abdelazim | Working with the AI and the design decisions |
| Youssef Mohamed Hamada | Testing the app and the user guide |
| Khaled Osama Abdelfattah | Checking the AI answers and the report |

The idea came from the three of us together.

## How we used AI

- **Claude** (an AI coding assistant) wrote the code, the design, the automatic
  tests and the first drafts of our documents, following our requests.
- **Google Gemini** works inside the app. It writes the answers, the quiz and the
  checklist.

Some places where the AI failed:

| What went wrong | What changed |
|-----------------|--------------|
| Gemini wrote "Gingivitis" (a disease) instead of "gingiva" (the gum) | The code checks that each explained term is in the lecture |
| Gemini invented an Arabic name that means nothing | The term stays in English and only its meaning is in Arabic |
| Gemini answered an Arabic question in English | The code detects the language and names it in the prompt |
| One answer took 270 seconds | A faster model and a backup model |
| The dark mode button stopped working after changing the language | The click code now listens to the whole page |

More details: [evaluation](docs/EVALUATION.md) and [AI usage log](docs/AI_USAGE_LOG.md).

## Test results (24 December 2026)

- 10 questions on the 4-page sample lecture: an expected page was shown for all 8
  normal questions, and both trap questions were refused. Khaled
  compared the answers with the lecture: 9 of 10 were correct. Claude compared them
  too and got the same result.
- Youssef tested the site on a real phone and found no problems.
- One test with a strange input failed: a question about "step -5" was answered
  with step 5. This is still open.
- All 65 automatic tests passed. They use a fake AI, so they check our code and not
  the quality of the AI.
- No dental student has tried the app yet. The sample lecture was made for testing. Results on long, real lectures may be
  weaker.

## Quick start (Windows)

Install Python 3.11 or newer, then double-click `start.bat`. The first time, it
installs everything and opens `.env`. Paste your Gemini key there and save.

## Manual setup (Windows PowerShell)

You need Python 3.11 or newer from [python.org](https://www.python.org/downloads/).
Run these commands inside the project folder.

```powershell
py -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

On macOS or Linux, use `python3 -m venv .venv`, `.venv/bin/python` and `cp`.

Then get a Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey),
open `.env`, and write it after `GEMINI_API_KEY=`. Never share or commit this file.

## Run the app

```powershell
.\.venv\Scripts\python -m streamlit run app.py --server.address localhost
```

Open http://localhost:8501 and upload a PDF. To try the app without a lecture,
click "No PDF? Try the sample lecture". It is **sample data, not course content**.

## Put it online (Streamlit Community Cloud, free)

1. Put this project in a GitHub repository. `.env` must never be there.
2. Open [share.streamlit.io](https://share.streamlit.io), sign in with GitHub,
   and create an app from the repository. The main file is `app.py`.
3. In "Advanced settings", write the key in "Secrets", in this form:
   `GEMINI_API_KEY = "your key"`
4. Deploy. The first start takes a few minutes.

All visitors share this one key. `src/limits.py` limits how much each visitor
and the whole site can use it in one hour. Change the numbers in `config.py`.
An app that nobody visits for 12 hours goes to sleep. Open it before a demo.

## Run the tests

The tests use a fake AI, so they need no key and no internet.

```powershell
.\.venv\Scripts\python -m pytest
```

## Run the evaluation

This uses your real key. Edit `eval/test_set.json` first, then:

```powershell
.\.venv\Scripts\python eval/run_eval.py
```

Open `eval/results.csv`, fill in the empty columns by hand, and write the
summary in `docs/EVALUATION.md`.

## How it works

```
PDF -> pdf_loader (text per page) -> indexer (chunks + embeddings -> ChromaDB)

Question -> embedding -> closest chunks -> strict prompt -> answer + pages
```

This method is called RAG (retrieval-augmented generation). The AI does not
choose the page numbers in answers. It names the excerpts it used, and our code
looks up their pages. In the quiz and the checklist the AI does write the page
number, and our code checks only that the page exists.

| File | Job |
|------|-----|
| `app.py` | The website: one page with all the sections |
| `config.py` | All settings and model names |
| `static/style.css` | Colors, dark mode, animations |
| `static/theme.js` | The dark mode button and its circle animation |
| `static/*.svg` | The drawings: tooth anatomy, logo, loading |
| `src/pdf_loader.py` | Reads the PDF page by page |
| `src/indexer.py` | Cuts, embeds, stores and searches the text |
| `src/qa.py` | Strict answers with page numbers |
| `src/quiz.py` | Makes and checks the MCQs |
| `src/checklist.py` | Extracts and checks the procedure steps |
| `src/llm.py` | All Gemini calls, retries and error messages |
| `src/limits.py` | Limits how much visitors can use the shared key |
| `src/texts.py` | Every sentence of the site, in English and Arabic |
| `src/ui.py` | HTML helpers, including right-to-left Arabic |
| `scripts/make_sample_pdf.py` | Creates the sample lecture |

## Common problems

| Problem | What to do |
|---------|------------|
| "The Gemini API key is missing" | Create `.env` and add the key |
| "Gemini does not know this model name" | Update the names in `config.py` |
| "Usage limit was reached" | Wait a minute, or try again tomorrow |
| "No readable text in this PDF" | The PDF is a scan. Use one with selectable text |
| Good questions are refused | Raise `MAX_DISTANCE` or `TOP_K` in `config.py` |

## Known limitations

- No OCR: scanned pages, pictures and diagrams are not read.
- Each question is independent. The app does not remember the previous one.
- The quiz and the checklist are written in the language of the lecture, also on
  the Arabic site.
- Refreshing the browser clears the screen. Uploading the same PDF again is fast.
- AI can still misread the lecture. Always check the source text.
- The lecture text is sent to Google Gemini. Do not upload patient information.
