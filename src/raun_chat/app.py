import uuid

import streamlit as st

from raun_chat.db import delete_session, get_history, list_sessions
from raun_chat.rag import answer

st.set_page_config(page_title="Raun Chat", layout="centered")


def new_chat() -> None:
    st.session_state.session_id = str(uuid.uuid4())


def open_chat(session_id: str) -> None:
    st.session_state.session_id = session_id


def delete_current_chat() -> None:
    delete_session(st.session_state.session_id)
    new_chat()


if "session_id" not in st.session_state:
    new_chat()


st.header("Raun Chat")
st.caption("Ask questions about your documents. Answers cite their sources.")

history = get_history(st.session_state.session_id, limit=200)
if not history:
    st.info("*Ask your questions here...")

for msg in history:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if question := st.chat_input("Ask about your documents"):
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("Searching documents..."):
            try:
                result = answer(st.session_state.session_id, question)
            except Exception as e:
                st.error(f"Something went wrong: {e}")
                st.stop()

        st.markdown(result.reply)
        with st.expander(f"Sources ({len(result.sources)})"):
            st.caption(f"Search query: {result.question}")
            for s in result.sources:
                st.markdown(f"**{s['source']}**, page {s['page']} · score {s['score']:.2f}")
                st.text(s["text"][:400] + ("..." if len(s["text"]) > 400 else ""))



with st.sidebar:
    st.button("New chat", on_click=new_chat, type="primary", width="stretch")

    st.subheader("Recent chats")
    sessions = list_sessions()
    
    if not sessions:
        st.caption("No chats available.")
        
    for sid, _started, first_msg in sessions:
        label = first_msg if len(first_msg) <= 40 else first_msg[:40] + "..."
        if sid == st.session_state.session_id:
            label = f"▸ {label}"
        st.button(label, key=f"s-{sid}", on_click=open_chat, args=(sid,), width="stretch")

    st.divider()
    st.button("Delete this chat", on_click=delete_current_chat, width="stretch")