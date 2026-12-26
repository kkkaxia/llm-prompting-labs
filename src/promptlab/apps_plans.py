"""Asks a running Ollama for the replies of labs 8, 10, 11 and 12.

python -m promptlab.apps_plans 08_slides --model llama3.1 --minutes 9
"""

from __future__ import annotations

import argparse
from pathlib import Path

from promptlab import coding, collect, drawings, gather, notes, reviews, slides
from promptlab.models import OllamaModel

PLANS = {
    "08_drawings": drawings.plan,
    "08_slides": slides.plan,
    "08_repairs": slides.repair_plan,
    "10_questions": notes.plan,
    "10_words": notes.words_plan,
    "10_widened": notes.widened_plan,
    "10_memory": notes.memory_plan,
    "11_write": coding.write_plan,
    "11_second": coding.second_plan,
    "11_review": coding.review_plan,
    "11_files": coding.file_plan,
    "12_reviews": reviews.plan,
    "12_marked": reviews.marked_plan,
    "12_orders": reviews.attack_plan,
    "12_counts": reviews.count_plan,
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", choices=PLANS)
    parser.add_argument("--model", default="llama3.1")
    parser.add_argument("--minutes", type=float, help="stop after so many minutes, the next run goes on from there")
    parser.add_argument("--out", type=Path, default=collect.ANSWERS, help="another folder repeats everything anew")
    options = parser.parse_args()
    model = OllamaModel(options.model)
    gather.gather(options.plan, PLANS[options.plan], model, options.out, minutes=options.minutes)


if __name__ == "__main__":
    main()
