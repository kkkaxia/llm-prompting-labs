"""Review sorter: a batch of reviews goes in, sorted records come out, and a person decides the doubtful ones.

streamlit run labs/12_review_pipeline/app.py
"""

import contextlib
import csv
import io

import streamlit as st

from promptlab import chat, reviews

st.set_page_config(page_title="Review sorter", page_icon=":material/inbox:", layout="wide")
state = st.session_state
state.setdefault("done", {})  # results by id: a run that was stopped goes on from here
state.setdefault("decided", {})  # what a person has chosen
state.setdefault("trouble", "")  # why the last run stopped

IN_A_ROW = 3  # after so many reviews without any answer the run stops


class Stopped(Exception):
    """The model does not answer any more."""


def example() -> str:
    table = io.StringIO()
    writer = csv.writer(table)
    writer.writerow(["id", "review"])
    writer.writerows((review.id, review.text) for review in reviews.known())
    return table.getvalue()


with st.sidebar:
    st.header("Settings")
    names = chat.installed()
    if not names:
        st.error("Ollama does not answer. Start it, download a model with `ollama pull llama3.1` and reload the page.")
        st.stop()
    name = st.selectbox("Model", names, index=names.index("llama3.1") if "llama3.1" in names else 0)
    repeats = st.slider("Replies to one review", 2, 5, 3)
    st.caption("When the replies differ, the review goes to a person.")
    file = st.file_uploader("CSV file with the columns id and review", type=["csv"])
    st.download_button("Example file", example(), "reviews.csv", "text/csv", width="stretch")
    if st.button("Start again", width="stretch"):
        state.done, state.decided, state.trouble = {}, {}, ""
        st.rerun()

st.title("Review sorter")
try:
    rows = reviews.rows_of(file.getvalue().decode("utf-8") if file else example())
except (ValueError, UnicodeDecodeError) as error:
    st.error(f"This file cannot be read: {error}")
    st.stop()

waiting = [row for row in rows if row[0] not in state.done]
st.caption(f"{len(rows)} reviews, {len(rows) - len(waiting)} sorted" + ("" if file else ", example file"))
if waiting and st.button("Sort the reviews" if len(waiting) == len(rows) else "Go on", type="primary"):
    bar, lost = st.progress(0.0), []
    state.trouble = ""

    def after(result: reviews.Result) -> None:
        if result.lost:  # it stays unsorted, so "Go on" sends it again
            lost.append(result)
            state.trouble = result.error
            if len(lost) == IN_A_ROW:
                raise Stopped
            return
        lost.clear()
        state.done[result.id] = result
        ready = sum(row[0] in state.done for row in rows)
        bar.progress(ready / len(rows), f"{ready} of {len(rows)}: {result.text[:80]}")

    with contextlib.suppress(Stopped):
        reviews.process(rows, chat.ChatModel(name), repeats, list(state.done.values()), after)
    st.rerun()
if waiting and state.trouble:
    st.error(
        f"The model did not answer ({state.trouble}). Sorted and kept: {len(rows) - len(waiting)} reviews. "
        "Check that Ollama is running and press the button again to go on."
    )

results = [state.done[row[0]] for row in rows if row[0] in state.done]
if results:
    doubtful = [result for result in results if result.person]
    clear = [result for result in results if not result.person]
    decided = [result for result in doubtful if result.id in state.decided]
    final = {r.id: state.decided.get(r.id, r.record) for r in clear + decided}

    columns = st.columns(4)
    columns[0].metric("Sorted by the program", len(clear))
    columns[1].metric("Left for a person", len(doubtful) - len(decided))
    columns[2].metric("Negative", sum(record["sentiment"] == "negative" for record in final.values()))
    columns[3].metric("Urgent", sum(record["urgent"] for record in final.values()))

    person, table = st.tabs(["For a person", "All records"])
    with person:
        open_cases = [result for result in doubtful if result.id not in state.decided]
        if not open_cases:
            st.success("Nothing is waiting for a decision.")
        for result in open_cases[:5]:
            with st.container(border=True):
                st.markdown(result.text or "*empty review*")
                same = f"{round(result.agreement * 100)}% of the replies agree"
                st.caption(f"{result.id}: " + (result.error or same))
                guess = result.record or {"topic": "other", "sentiment": "neutral", "urgent": False}
                a, b, c, d = st.columns([2, 2, 1, 1], vertical_alignment="bottom")
                topic = a.selectbox("Topic", reviews.TOPICS, reviews.TOPICS.index(guess["topic"]), key=f"t{result.id}")
                place = reviews.SENTIMENTS.index(guess["sentiment"])
                sentiment = b.selectbox("Sentiment", reviews.SENTIMENTS, place, key=f"s{result.id}")
                urgent = c.checkbox("Urgent", guess["urgent"], key=f"u{result.id}")
                if d.button("Save", key=f"d{result.id}", width="stretch"):
                    state.decided[result.id] = {"topic": topic, "sentiment": sentiment, "urgent": urgent}
                    st.rerun()
        if len(open_cases) > 5:
            st.caption(f"{len(open_cases) - 5} more will appear when these are done.")
    with table:
        listed = [
            {"id": r.id, "review": r.text}
            | {field: final.get(r.id, {}).get(field) for field in reviews.FIELDS}
            | {"decided by": "person" if r.id in state.decided else "waiting" if r.person else "program"}
            for r in results
        ]
        st.dataframe(listed, width="stretch", hide_index=True)
        text = io.StringIO()
        writer = csv.DictWriter(text, list(listed[0]))
        writer.writeheader()
        writer.writerows(listed)
        st.download_button("Download the records", text.getvalue(), "records.csv", "text/csv")
