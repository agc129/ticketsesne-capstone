"""TicketSense help desk: a chat with the order desk.

Start the API first, then run:  uv run streamlit run ui.py
"""

import os
import uuid
from typing import Literal

import httpx
import streamlit as st

API_URL = os.environ.get("TICKETSENSE_API", "http://127.0.0.1:8000")
AVATARS = {"user": ":material/person:", "assistant": ":material/support_agent:"}
RESULTS: dict[str, tuple[str, Literal["blue", "orange", "green"]]] = {  # the API's action -> words and colour
    "SHARE_STATUS": ("Status shared", "green"),
    "CANCEL_ORDER": ("Order cancelled", "green"),
    "START_REFUND": ("Refund started", "green"),
    "PLACE_ORDER": ("Order placed", "green"),
    "SHARE_POLICY": ("Policy shared", "green"),
    "OFFER_RETURN": ("Return offered", "blue"),
    "ASK_ORDER_ID": ("Order number needed", "blue"),
    "ASK_ORDER_DETAILS": ("Order details needed", "blue"),
    "ESCALATE": ("Sent to a person", "orange"),
}


def ask(text):
    """Send one message to the API and return the chat entry for its answer."""
    ticket = {"ticket_id": f"UI-{uuid.uuid4().hex[:6]}", "text": text}
    try:
        response = httpx.post(f"{API_URL}/tickets", json=ticket, timeout=120)
        response.raise_for_status()
    except httpx.HTTPError:
        return {"role": "assistant", "text": f"The order desk did not answer. Is the API running at {API_URL}?"}
    answer = response.json()
    return {"role": "assistant", "text": answer["reply"], "intent": answer["intent"], "action": answer["action"]}


def show_message(entry):
    with st.chat_message(entry["role"], avatar=AVATARS[entry["role"]]):
        st.text(entry["text"])  # plain text: a message must never be able to format the page
        if "action" in entry:
            result, color = RESULTS[entry["action"]]
            topic = "Other request" if entry["intent"] == "OTHER" else entry["intent"].replace("_", " ").capitalize()
            with st.container(horizontal=True, gap="small"):
                st.badge(result, color=color)
                st.badge(topic, color="gray")


st.set_page_config(page_title="TicketSense", page_icon="📦")
chat = st.session_state.setdefault(
    "chat", [{"role": "assistant", "text": "Hello, this is Kartly's order desk. How can I help?"}]
)

st.title("TicketSense", anchor=False)
st.caption("Kartly order desk")
for entry in chat:
    show_message(entry)

if text := (st.chat_input("Type a message, for example: Where is my order KRT-123456?", max_chars=2000) or "").strip():
    chat.append({"role": "user", "text": text})
    show_message(chat[-1])
    with st.spinner("Checking..."):
        chat.append(ask(text))
    show_message(chat[-1])
