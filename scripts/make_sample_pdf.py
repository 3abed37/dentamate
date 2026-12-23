"""Create sample_data/sample_lecture.pdf.

This is SAMPLE DATA written only to test the app. It is not real course content.
Run it with:  python scripts/make_sample_pdf.py
"""

from pathlib import Path

import pymupdf

OUTPUT = Path(__file__).resolve().parent.parent / "sample_data" / "sample_lecture.pdf"
SAMPLE_NOTE = "SAMPLE DATA for testing DentaMate - not real course content"

# One item per page: (title, body text).
PAGES = [
    (
        "Rubber Dam Isolation: Introduction",
        """A rubber dam is a thin sheet of latex or non-latex material that isolates one or more teeth from the rest of the mouth during treatment.

Main advantages:
- It keeps the working field dry and clean.
- It protects the patient from swallowing or inhaling small instruments.
- It retracts the soft tissues and improves visibility.
- It reduces contamination of the root canal by saliva.

Isolation means keeping the operating field free from saliva, blood and soft tissue. Rubber dam isolation is strongly recommended during root canal treatment.""",
    ),
    (
        "Instruments and Materials",
        """The rubber dam kit contains the following items:

- Rubber dam sheet: available in different thicknesses and colors.
- Rubber dam punch: makes holes of different sizes in the sheet.
- Rubber dam clamp (retainer): holds the sheet around the anchor tooth.
- Clamp forceps: carries, opens and places the clamp.
- Rubber dam frame: holds the edges of the sheet outside the mouth.
- Dental floss: passes the sheet through the contacts and secures the clamp.

Parts of a clamp: the bow connects the two jaws, and each jaw has prongs (points) that touch the tooth. A stable clamp has four-point contact with the tooth below the height of contour.""",
    ),
    (
        "Procedure: Placing the Rubber Dam",
        """Follow these steps in order:

1. Ask the patient about latex allergy and explain the procedure.
2. Check the contacts between the teeth with dental floss.
3. Select a suitable clamp and tie dental floss around its bow.
4. Mark and punch the holes in the rubber dam sheet.
5. Try the clamp on the anchor tooth and check that it is stable.
6. Place the sheet over the clamp and the anchor tooth.
7. Attach the frame to stretch and hold the sheet.
8. Pass the sheet through the contacts with dental floss.
9. Invert (tuck) the edges of the sheet around the necks of the teeth.
10. Check the seal, the patient's breathing and the patient's comfort.""",
    ),
    (
        "Precautions and Removal",
        """Precautions:
- Use a non-latex sheet if the patient has a latex allergy.
- Always tie floss to the clamp so it can be recovered if it breaks or slips.
- Do not cover the patient's nose with the sheet.
- A clamp that is placed badly can injure the gingiva.

Removal:
1. Cut the rubber between the teeth with scissors while protecting the soft tissues.
2. Remove the clamp with the clamp forceps.
3. Remove the sheet and the frame together.
4. Inspect the sheet to make sure that no piece is missing.
5. Rinse the mouth and massage the gingiva around the anchor tooth.""",
    ),
]


def main() -> None:
    document = pymupdf.open()  # A new empty PDF.
    for number, (title, body) in enumerate(PAGES, start=1):
        page = document.new_page()  # A4 size by default.
        page.insert_text((60, 45), SAMPLE_NOTE, fontsize=9, color=(0.7, 0.3, 0.1))
        page.insert_text((60, 90), title, fontsize=18, color=(0.1, 0.4, 0.4))
        space_left = page.insert_textbox(
            pymupdf.Rect(60, 115, 535, 760), body, fontsize=12, lineheight=1.5
        )
        # A negative number means the text did not fit and nothing was written.
        if space_left < 0:
            raise RuntimeError(f"The text of page {number} is too long.")
        page.insert_text((280, 810), f"Page {number}", fontsize=10)

    OUTPUT.parent.mkdir(exist_ok=True)
    document.save(OUTPUT)
    print(f"Created {OUTPUT}")


if __name__ == "__main__":
    main()
