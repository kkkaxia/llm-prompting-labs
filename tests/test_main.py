"""What the command line says when something is missing on the computer."""

import sys

import pytest

from promptlab import __main__ as command


def said(monkeypatch, *words: str) -> str:
    monkeypatch.setattr(sys, "argv", ["promptlab", *words])
    with pytest.raises(SystemExit) as stopped:
        command.main()
    return str(stopped.value)


def test_a_missing_key_is_said_in_one_sentence(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    assert said(monkeypatch, "ask", "2 + 2?", "--with", "groq") == (
        "Groq needs a key. Set it first: export GROQ_API_KEY=..."
    )


@pytest.mark.parametrize(
    ("package", "source", "extra"),
    [("torch", "local", "local"), ("groq", "groq", "cloud"), ("ollama", "ollama", "cloud")],
)
def test_a_missing_package_comes_with_the_command_that_installs_it(monkeypatch, package, source, extra):
    monkeypatch.setitem(sys.modules, package, None)  # makes "import package" fail
    message = said(monkeypatch, "ask", "2 + 2?", "--with", source)
    assert message == f'The package {package} is not installed. Install it with: pip install -e ".[{extra}]"'


def test_a_silent_ollama_is_explained(monkeypatch):
    monkeypatch.setenv("OLLAMA_HOST", "http://127.0.0.1:9")  # a port where nothing listens
    assert "ollama pull llama3.1" in said(monkeypatch, "ask", "2 + 2?", "--with", "ollama")
