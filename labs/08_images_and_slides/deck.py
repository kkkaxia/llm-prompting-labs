"""Builds slides.pptx from one saved reply. The picture was drawn by FLUX.1 schnell from the same colour codes.

python labs/08_images_and_slides/deck.py
"""

from pathlib import Path

from promptlab import gather, slides

HERE = Path(__file__).parent
BRIEF, PLACE = "exams", 1  # the first slide mentions the planner that the picture shows


def main() -> None:
    brief = slides.briefs()[BRIEF]
    replies = [
        row["text"] for row in gather.read("08_slides", "llama3.1") if (row["brief"], row["way"]) == (BRIEF, "schema")
    ]
    good = next(reply for reply in replies if not slides.complaints(reply, brief))
    slides.build(slides.read(good), brief["title"], {PLACE: HERE / "pictures" / "desk.png"}, HERE / "slides.pptx")
    print("saved slides.pptx")


if __name__ == "__main__":
    main()
