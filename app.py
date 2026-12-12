import streamlit as st
from chatbot import ask

st.set_page_config(page_title="Ibsen study bot")
st.title("Ibsen study bot")
st.caption("A Doll's House, Ghosts, Hedda Gabler, The Master Builder. Answers come only from the source texts, as hints rather than essays.")

if "history" not in st.session_state:
    st.session_state.history = []
    st.session_state.last = ""

for role, text in st.session_state.history:
    with st.chat_message(role):
        st.markdown(text)

question = st.chat_input("Ask me / Spør meg")
if question:
    st.session_state.history.append(("user", question))
    with st.chat_message("user"):
        st.markdown(question)
    with st.chat_message("assistant"):
        try:
            with st.spinner("Searching the plays..."):
                answer = ask(question, st.session_state.last)
        except Exception as e:
            st.exception(e)
            answer = f"Something went wrong ({type(e).__name__}). Try again in a moment."
        st.markdown(answer.replace("\n", "  \n"))
    st.session_state.history.append(("assistant", answer.replace("\n", "  \n")))
    st.session_state.last = question