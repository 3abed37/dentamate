# DentaMate evaluation

> Template. Replace every line that starts with "TODO" with your own results.

## 1. Method

1. We wrote test questions from a real lecture in `eval/test_set.json`, with the
   expected answer and page. Some are "trap" questions whose answer is not in
   the lecture.
2. We ran `python eval/run_eval.py`, which asks the app every question and saves
   `eval/results.csv`.
3. The script checked the page numbers. We checked the other criteria by hand.

- TODO: lecture used (name, number of pages):
- TODO: number of normal questions and number of trap questions:
- TODO: date, chat model and embedding model (see `config.py`):
- TODO: who reviewed the answers:

## 2. Criteria

| Criterion | How we judge it | Column |
|-----------|-----------------|--------|
| Correct answer | The meaning matches the expected answer (yes / partly / no) | `answer_correct` |
| Correct page citation | An expected page is cited. For a trap, no page is cited. Automatic. | `page_correct` |
| Hallucination | The answer contains something that is not in the lecture (yes / no) | `hallucination` |
| Egyptian-Arabic quality | 1 = wrong or very formal, 3 = understandable, 5 = clear, natural and correct | `arabic_quality (1-5)` |

`page_correct` only says that a right page was among the cited pages. It does
not prove that the answer is right.

## 3. Results

| Measure | Result |
|---------|--------|
| Correct answers | TODO: _ of _ |
| Correct page citations | TODO: _ of _ |
| Answers with a hallucination | TODO: _ of _ |
| Trap questions refused | TODO: _ of _ |
| Average Egyptian-Arabic quality | TODO: _ of 5 |

TODO: write two or three sentences about what these numbers mean.

## 4. Where the AI failed and how we fixed it

| Question | What went wrong | Likely cause | What we changed | Result after the change |
|----------|-----------------|--------------|-----------------|-------------------------|
| Why do we use a rubber dam? (asked in Arabic) | It took 270 seconds | `gemini-3.8-flash` was overloaded and timed out | Faster model, a backup model and a 40-second limit (`config.py`, `src/llm.py`) | 2 to 14 seconds in our checks |
| Why do we use a rubber dam? (asked in Arabic) | The answer was in English | The language rule was too weak | Our code detects Arabic letters and names the language (`language_rule`) | Answered in Egyptian Arabic |
| What precautions should I remember? | It wrote "Gingivitis" for the gum, instead of "gingiva" | The AI copied the example in our prompt | New example, and a check that each English term is in the lecture (`clean_terms`) | "Gingiva" in 3 of 3 repeats |
| Which instruments or materials are mentioned? | It called the rubber dam clamp "شاش كلوتش", which means nothing | We asked for an Arabic name of each term, and the AI invented one | The term stays in English, and the AI explains only its meaning | No invented names in 7 questions, asked twice. Small spelling mistakes still happen |
| What is the function of the clamp forceps? | One Arabic line had a wrong word and Thai letters | The small model is weaker in Arabic | We remove lines with strange letters and ask only for hard terms | TODO: check again with your lecture |
| Who won the 2018 world cup? | Refused, but only by the AI, not by our distance check | `MAX_DISTANCE` was too high (0.75) | Lowered to 0.5 after measuring distances | Refused without asking the AI |
| TODO: your own findings | | | | |

The first five rows were found by the AI coding assistant (Claude) on the sample
lecture in December 2026. Repeat them yourself, then add your own.

Ideas for what to check: was the right chunk retrieved (`TOP_K`)? Was it removed
(`MAX_DISTANCE`)? Was the prompt in `src/qa.py` unclear?

## 5. Student user feedback

| Student (no real names) | Year | What they liked | What was confusing | Rating (1-5) |
|-------------------------|------|-----------------|--------------------|--------------|
| Student A | TODO | | | |
| Student B | TODO | | | |

TODO: what did you change because of this feedback?
