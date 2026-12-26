"""Code assistant: talks about a file, writes a function and checks it with tests in a separate process.

streamlit run labs/11_code_assistant/app.py
"""

import json

import streamlit as st

from promptlab import chat, coding, functions, sandbox

st.set_page_config(page_title="Code assistant", page_icon=":material/code:", layout="wide")
state = st.session_state
state.setdefault("talk", [])
state.setdefault("tries", [])  # every version of the function with the results of its tests

with st.sidebar:
    st.header("Settings")
    names = chat.installed()
    if not names:
        st.error("Ollama does not answer. Start it, download a model with `ollama pull llama3.1` and reload the page.")
        st.stop()
    name = st.selectbox("Model", names, index=names.index("llama3.1") if "llama3.1" in names else 0)

model = chat.ChatModel(name)
st.title("Code assistant")
write, talk = st.tabs(["Write and test", "Talk about code"])


def ask(request: list[dict]) -> str:
    try:
        with st.spinner("The model is writing..."):
            return model.ask([request], coding.SETTINGS)[0].text
    except Exception as error:
        st.error(f"The model did not answer: {error}")
        st.stop()


def read_cases(rows: list[dict]) -> list[tuple[list, object]]:
    """Tests from the table. Arguments and results are written as JSON."""
    cases = []
    for row in rows:
        if (row["arguments"] or "").strip():
            arguments = json.loads(f"[{row['arguments']}]")
            cases.append((arguments, json.loads(row["result"])))
    return cases


with write:
    example = functions.BY_NAME[st.selectbox("Example", functions.BY_NAME, on_change=lambda: state.tries.clear())]
    left, right = st.columns([3, 2])
    asked = left.text_area("What the function should do", example.asked, height=170, key=f"asked {example.name}")
    function = left.text_input("Name of the function", example.name, key=f"name {example.name}")
    rows = [{"arguments": json.dumps(a)[1:-1], "result": json.dumps(r)} for a, r in example.shown]
    right.markdown("Tests, written as JSON")
    rows = right.data_editor(rows, num_rows="dynamic", key=f"tests {example.name}", width="stretch")

    if left.button("Write the function", type="primary"):
        state.tries = [{"code": sandbox.code_of(ask(coding.chat("Write", asked))), "failed": None}]
        state.pop("read", None)

    for number, attempt in enumerate(state.tries, 1):
        st.subheader(f"Version {number}")
        st.code(attempt["code"], language="python")
        if attempt["failed"] == []:
            st.success("All tests pass.")
        elif attempt["failed"]:
            st.error("Some tests fail:\n" + "\n".join(f"- `{line}`" for line in attempt["failed"]))

    if state.tries and state.tries[-1]["failed"] is None:
        seen = st.checkbox("I have read this version and want to run it", key=f"read {len(state.tries)}")
        if st.button("Run the tests", disabled=not seen):
            try:
                cases = read_cases(rows)
            except json.JSONDecodeError as error:
                st.error(f"A test is not written as JSON: {error}")
                st.stop()
            state.tries[-1]["failed"] = sandbox.failures(state.tries[-1]["code"], function, cases)
            st.rerun()
    elif state.tries and state.tries[-1]["failed"] and st.button("Send the results back to the model"):
        latest = state.tries[-1]
        before = [
            *coding.chat("Write", asked),
            {"role": "assistant", "content": f"```python\n{latest['code']}\n```"},
            {"role": "user", "content": coding.repair_request(latest["failed"])},
        ]
        state.tries.append({"code": sandbox.code_of(ask(before)), "failed": None})
        st.rerun()

with talk:
    mode = st.segmented_control("Task", ["Explain", "Find a mistake", "Write tests"], default="Explain") or "Explain"
    file = st.file_uploader("The whole file goes to the model", type=["py"])
    for message in state.talk:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
    message = st.chat_input("Ask about the file or paste code")
    if message:
        with st.chat_message("user"):
            st.markdown(message)
        content = message
        if file:
            content += f"\n\nFile {file.name}:\n```python\n{file.getvalue().decode('utf-8', errors='replace')}\n```"
        request = coding.chat(mode, content, chat.window(state.talk, 4))
        try:
            with st.chat_message("assistant"):
                reply = st.write_stream(model.stream(request, coding.SETTINGS))
        except Exception as error:
            st.error(f"The model did not answer: {error}")
            st.stop()
        state.talk += [{"role": "user", "content": message}, {"role": "assistant", "content": reply}]
        st.rerun()
