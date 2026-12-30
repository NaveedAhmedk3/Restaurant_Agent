import logging
import streamlit as st
from agent import Session, agent, get_model

st.set_page_config(page_title="Saffron Courtyard", page_icon="🍲")
st.title("Saffron Courtyard")
st.caption("Menu poochein, khana order karein, table book karein ya complaint darj karein.")

state = st.session_state
state.setdefault("chat", [])
state.setdefault("history", [])
state.setdefault("session", Session())

quick = None
with st.sidebar:
    st.subheader("Quick actions")
    for label in ["Menu dikhayein", "Opening hours kya hain?", "Mujhe order karna hai",
                  "Table book karni hai", "Complaint karni hai"]:
        if st.button(label, use_container_width=True):
            quick = label
    st.subheader("Aap ki IDs")
    ids_box = st.container()
    if st.button("Nayi chat"):
        state.clear()
        st.rerun()

for role, text in state.chat:
    st.chat_message(role).markdown(text)

prompt = st.chat_input("Apna message likhein") or quick
if prompt:
    st.chat_message("user").markdown(prompt)
    state.session.turn += 1
    saved = len(state.session.ids)
    try:
        with st.spinner("Likh raha hai..."):
            result = agent.run_sync(prompt, deps=state.session, model=get_model(),
                                    message_history=state.history)
        reply, state.history = result.output, result.all_messages()
    except RuntimeError as e:
        reply = str(e)
    except Exception:
        logging.exception("Agent error")
        reply = "Maazrat, jawab nahi mil saka. Gemini key, model aur internet check karein."
        # Agar save ho chuka tha to ID zaroor dikhayein
        for kind, i in state.session.ids[saved:]:
            reply += f"\n\n{kind} save ho gaya hai. ID: {i}"
    st.chat_message("assistant").markdown(reply)
    state.chat += [("user", prompt), ("assistant", reply)]

with ids_box:
    for kind, i in state.session.ids:
        st.write(kind)
        st.code(i, language=None)
    if not state.session.ids:
        st.write("Order ya booking ke baad ID yahan aayegi.")
