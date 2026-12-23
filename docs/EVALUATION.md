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
| TODO | | | | |

Ideas for what to check: was the right chunk retrieved (`TOP_K`)? Was it removed
(`MAX_DISTANCE`)? Was the prompt in `src/qa.py` unclear?

## 5. Student user feedback

| Student (no real names) | Year | What they liked | What was confusing | Rating (1-5) |
|-------------------------|------|-----------------|--------------------|--------------|
| Student A | TODO | | | |
| Student B | TODO | | | |

TODO: what did you change because of this feedback?
