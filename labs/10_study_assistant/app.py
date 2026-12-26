"""Study assistant: answers from your notes, with their sources, a memory of a chosen length and pinned facts.

streamlit run labs/10_study_assistant/app.py
"""

import streamlit as st

from promptlab import chat, notes
from promptlab.models import Settings

st.set_page_config(page_title="Study assistant", page_icon=":material/menu_book:", layout="wide")
state = st.session_state
state.setdefault("history", [])
state.setdefault("details", {})  # place of a reply in the history: its fragments and counts

with st.sidebar:
    st.header("Settings")
    names = chat.installed()
    if not names:
        st.error("Ollama does not answer. Start it, download a model with `ollama pull llama3.1` and reload the page.")
        st.stop()
    name = st.selectbox("Model", names, index=names.index("llama3.1") if "llama3.1" in names else 0)
    files = st.file_uploader("Your notes (.md or .txt)", type=["md", "txt"], accept_multiple_files=True)
    use_notes = st.toggle("Search the notes", value=True)
    more_words = st.toggle("Let the model add search words", value=False, disabled=not use_notes)
    last = st.slider("Messages remembered", 0, 20, notes.LAST, 2)
    pinned = st.text_area("Pinned facts, sent with every question", height=80)
    if st.button("New conversation", width="stretch"):
        state.history, state.details = [], {}
        st.rerun()

texts = {f.name: f.getvalue().decode("utf-8", errors="replace") for f in files} if files else notes.notes()


@st.cache_resource
def search_in(texts: dict[str, str]) -> notes.Search | None:
    fragments = [fragment for source, text in texts.items() for fragment in notes.split(source, text)]
    return notes.Search(fragments) if fragments else None


def show_details(details: dict) -> None:
    if details["found"]:
        with st.expander(f"Fragments used: {len(details['found'])}"):
            for source, text, score in details["found"]:
                st.markdown(f"**{source}**, similarity {score:.2f}")
                st.caption(text)
    st.caption(details["counts"])


st.title("Study assistant")
st.caption("Example notes about a weather station" if not files else f"{len(texts)} of your files")
for place, message in enumerate(state.history):
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if place in state.details:
            show_details(state.details[place])

if question := st.chat_input("Ask about the notes"):
    with st.chat_message("user"):
        st.markdown(question)
    model = chat.ChatModel(name)
    settings = Settings(temperature=0.2, max_tokens=400, context=notes.CONTEXT)
    index, found = search_in(texts) if use_notes else None, []
    try:
        if index:
            words = ""
            if more_words:
                ask = [{"role": "system", "content": notes.MORE_WORDS}, {"role": "user", "content": question}]
                words = model.ask([ask], settings)[0].text
            found = index.find(f"{question} {words}")
        if use_notes:
            request = notes.with_fragments(question, found, chat.window(state.history, last), pinned)
        else:
            request = notes.remembered(state.history, question, last, pinned)
        with st.chat_message("assistant"):
            reply = st.write_stream(model.stream(request, settings))
    except Exception as error:
        st.error(f"The model did not answer: {error}")
        st.stop()
    counts = f"{model.last.input_tokens} tokens sent, {model.last.output_tokens} received"
    counts += f", first words after {model.first_piece or 0:.1f} s, all after {model.last.seconds:.1f} s"
    state.history += [{"role": "user", "content": question}, {"role": "assistant", "content": reply}]
    state.details[len(state.history) - 1] = {
        "found": [(fragment.source, fragment.text, score) for fragment, score in found],
        "counts": counts,
    }
    st.rerun()

if state.history:
    speakers = {"user": "Question", "assistant": "Answer"}
    saved = "\n\n".join(f"**{speakers[m['role']]}:** {m['content']}" for m in state.history)
    st.sidebar.download_button("Save the conversation", saved, "conversation.md", width="stretch")
