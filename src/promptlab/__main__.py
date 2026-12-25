"""Command line: python -m promptlab collect PLAN --model NAME, or python -m promptlab ask "question"."""

from __future__ import annotations

import argparse
from pathlib import Path

from promptlab import collect, prompts
from promptlab.local import WEIGHTS, LocalModel
from promptlab.models import GroqModel, OllamaModel, Settings


def main() -> None:
    parser = argparse.ArgumentParser(prog="promptlab", description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    gather = actions.add_parser("collect", help="ask a local model everything a lab needs and save the answers")
    gather.add_argument("plan", choices=[*collect.PLANS, "first_tokens"])
    gather.add_argument("--model", default="qwen-0.5b", help=f"{', '.join(WEIGHTS)}, or any model that Ollama has")
    gather.add_argument("--device", choices=["cpu", "mps", "cuda"])
    gather.add_argument("--out", type=Path, default=collect.ANSWERS, help="another folder repeats everything anew")
    gather.add_argument("--seed", type=int, default=0)
    gather.add_argument("--batches", type=int, help="stop after so many batches")
    gather.add_argument("--batch", type=int, help="questions asked at once")
    ask = actions.add_parser("ask", help="ask one question")
    ask.add_argument("question")
    ask.add_argument("--with", dest="source", choices=["local", "ollama", "groq"], default="local")
    ask.add_argument("--model", help="name of the model, e.g. qwen-0.5b, llama3.1, openai/gpt-oss-120b")
    ask.add_argument("--temperature", type=float, default=0.0)
    options = parser.parse_args()

    if options.action == "collect":
        local = options.model in WEIGHTS
        model = LocalModel(options.model, options.device) if local else OllamaModel(options.model)
        if options.plan == "first_tokens":
            collect.first_tokens(model, options.out)
            return
        size = options.batch or (collect.BATCH if local else 1)  # Ollama answers one question at a time
        collect.collect(options.plan, model, options.out, seed=options.seed, size=size, stop_after=options.batches)
        return
    sources = {"local": (LocalModel, "qwen-0.5b"), "ollama": (OllamaModel, "llama3.1")}
    kind, usual = sources.get(options.source, (GroqModel, "openai/gpt-oss-120b"))
    settings = Settings(temperature=options.temperature)
    answer = kind(options.model or usual).ask([prompts.ask_plainly(options.question)], settings)[0]
    print(answer.text)
    print(f"\n{answer.input_tokens} tokens in, {answer.output_tokens} out, {answer.seconds:.1f} s")


if __name__ == "__main__":
    main()
