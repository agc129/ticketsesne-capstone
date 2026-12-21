"""TicketSense page: sends a customer message to the API and shows the answer.

Start the API first, then run:  uv run streamlit run ui.py
"""

import os
import uuid

import httpx
import streamlit as st

API_URL = os.environ.get("TICKETSENSE_API", "http://127.0.0.1:8000")

st.set_page_config(page_title="TicketSense", page_icon="📦")
st.title("TicketSense")
st.caption("Kartly order desk: track, cancel, refund, refund policy, or place an order.")

with st.form("ticket"):
    text = st.text_area("Customer message", placeholder="Where is my order KRT-123456?", max_chars=2000)
    sent = st.form_submit_button("Send")

if sent and text.strip():
    try:
        with st.spinner("Working on it..."):
            response = httpx.post(
                f"{API_URL}/tickets", json={"ticket_id": f"UI-{uuid.uuid4().hex[:6]}", "text": text}, timeout=120
            )
            response.raise_for_status()
    except httpx.HTTPError as err:
        st.error(f"The API at {API_URL} did not answer ({type(err).__name__}). Is it running?")
    else:
        answer = response.json()
        (st.warning if answer["needs_human"] else st.success)(answer["reply"])
        intent, action, human = st.columns(3)
        intent.metric("Intent", answer["intent"])
        action.metric("Action", answer["action"])
        human.metric("Needs a human", "Yes" if answer["needs_human"] else "No")
elif sent:
    st.info("Type a message first.")
