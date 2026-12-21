"""TicketSense help desk: the chat on the left, the live order record on the right, every order in the second tab.

Start the API first, then run:  uv run streamlit run ui.py
"""

import os
import re
import uuid
from datetime import date
from typing import Literal

import httpx
import streamlit as st

API_URL = os.environ.get("TICKETSENSE_API", "http://127.0.0.1:8000")
Color = Literal["blue", "orange", "green", "gray"]
STATUS_COLORS: dict[str, Color] = {
    "placed": "blue",
    "packed": "blue",
    "shipped": "orange",
    "delivered": "green",
    "cancelled": "gray",
}
AVATARS = {"user": ":material/person:", "assistant": ":material/support_agent:"}
RESULTS: dict[str, tuple[str, Color]] = {  # the API's action -> the words and colour on the page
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


def load_orders():
    """Every order by id, or None when the API is not running."""
    try:
        response = httpx.get(f"{API_URL}/orders", timeout=5)
        response.raise_for_status()
    except httpx.HTTPError:
        return None
    return {order["order_id"]: order for order in response.json()}


def ask(text):
    """Send one message to the API and return the chat entry for its answer."""
    ticket = {"ticket_id": f"UI-{uuid.uuid4().hex[:6]}", "text": text}
    try:
        response = httpx.post(f"{API_URL}/tickets", json=ticket, timeout=120)
        response.raise_for_status()
    except httpx.HTTPError:
        return {"role": "assistant", "text": "The order desk did not answer. Please send your message again."}
    answer = response.json()
    return {"role": "assistant", "text": answer["reply"], "intent": answer["intent"], "action": answer["action"]}


def nice_date(iso_date):
    return date.fromisoformat(iso_date).strftime("%d %b %Y") if iso_date else None


def examples(orders):
    """One ready message per job, each with an order it works for."""

    def first(*statuses):
        return next((order_id for order_id, order in orders.items() if order["status"] in statuses), "KRT-")

    refundable = [o for o in orders.values() if o["delivery_date"] and not o["refund"] and o["amount_inr"] <= 5000]
    newest = max(refundable, key=lambda order: order["delivery_date"], default={"order_id": "KRT-"})
    return {
        "Track order": f"Where is my order {first('shipped')}?",
        "Cancel order": f"Please cancel my order {first('placed', 'packed')}",
        "Get refund": f"I want my money back for order {newest['order_id']}",
        "Refund policy": "When can I get a refund?",
        "Place order": "Please order 2 yoga mats to 12 MG Road, Pune 411001",
    }


def show_message(entry):
    with st.chat_message(entry["role"], avatar=AVATARS[entry["role"]]):
        st.text(entry["text"])  # plain text: a message must never be able to format the page
        if "action" in entry:
            result, color = RESULTS.get(entry["action"], (entry["action"], "gray"))
            topic = "Other request" if entry["intent"] == "OTHER" else entry["intent"].replace("_", " ").capitalize()
            with st.container(horizontal=True, gap="small"):
                st.badge(result, color=color)
                st.badge(topic, color="gray")


def show_order(order):
    with st.container(horizontal=True, vertical_alignment="center"):
        st.subheader(order["order_id"], anchor=False, width="content")
        st.badge(order["status"].capitalize(), color=STATUS_COLORS[order["status"]])
    refund = order["refund"]
    record = {
        "Customer": f"{order['customer']} ({order['customer_id']})" if order["customer"] else None,
        "Deliver to": ", ".join(part for part in (order["address"], order["city"], order["pincode"]) if part),
        "Item": f"{order['quantity']} × {order['item']} ({order['item_id']})",
        "Total": f"₹{order['amount_inr']:,}",
        "Payment": order["payment_method"],
        "Ordered": nice_date(order["order_date"]),
        "Shipped": nice_date(order["ship_date"]),
        "Delivered": nice_date(order["delivery_date"]),
        "Expected": None if order["delivery_date"] or order["status"] == "cancelled" else nice_date(order["eta"]),
        "Courier": order["courier"],
        "Tracking": order["tracking_id"],
        "Refund": f"₹{refund['amount_inr']:,} {refund['status']}, started {nice_date(refund['initiated_on'])}"
        if refund
        else "None",
    }
    record = {field: value for field, value in record.items() if value}
    st.table(
        {"Field": list(record), "Value": list(record.values())}, border="horizontal", hide_index=True, hide_header=True
    )


def show_all_orders(orders):
    find, pick = st.columns([2, 3], vertical_alignment="bottom")
    words = find.text_input("Search", placeholder="Order number, customer or item").lower()
    status = pick.pills("Status", list(STATUS_COLORS), format_func=str.capitalize)
    rows = [
        {
            "Order": order["order_id"],
            "Customer": order["customer"] or "New order",
            "Item": f"{order['quantity']} × {order['item']}",
            "Total": order["amount_inr"],
            "Status": order["status"].capitalize(),
            "Ordered": date.fromisoformat(order["order_date"]),
            "Refund": order["refund"]["status"].capitalize() if order["refund"] else "None",
        }
        for order in orders.values()
        if (not status or order["status"] == status)
        and words in f"{order['order_id']} {order['customer']} {order['item']}".lower()
    ]
    rows.sort(key=lambda row: row["Ordered"], reverse=True)
    st.caption(f"{len(rows)} of {len(orders)} orders, newest first")
    if rows:
        columns = {
            "Total": st.column_config.NumberColumn(format="₹%d"),
            "Ordered": st.column_config.DateColumn(format="DD MMM YYYY"),
        }
        st.dataframe(rows, hide_index=True, height=520 if len(rows) > 13 else "content", column_config=columns)
    else:
        st.info("No order matches. Try a different word or status.")


st.set_page_config(page_title="TicketSense", page_icon="📦", layout="wide")
chat = st.session_state.setdefault("chat", [])
orders = load_orders()

with st.container(horizontal=True, vertical_alignment="bottom"):
    st.title("TicketSense", anchor=False, width="content")
    st.caption("Kartly order desk", width="content")
if orders is None:
    st.error("The order desk is offline. Start the API, then reload this page.")
    st.code("uv run --env-file .env fastapi dev main.py", language="bash")
    st.stop()

desk_tab, orders_tab = st.tabs(["Help desk", "All orders"])
with orders_tab:
    show_all_orders(orders)
with desk_tab:
    chat_side, order_side = st.columns([3, 2], gap="large")

with chat_side:
    messages = st.container(height=330, autoscroll=True)
    with st.container(horizontal=True, gap="small"):
        clicked = [message for label, message in examples(orders).items() if st.button(label)]
    typed = st.chat_input("Type a message, for example: Where is my order KRT-123456?", max_chars=2000)

with messages:
    if not chat and not typed and not clicked:
        show_message({"role": "assistant", "text": "Hello, this is Kartly's order desk. How can I help?"})
    for entry in chat:
        show_message(entry)
    if text := (typed or "").strip() or next(iter(clicked), None):
        chat.append({"role": "user", "text": text})
        show_message(chat[-1])
        with st.chat_message("assistant", avatar=AVATARS["assistant"]), st.spinner("Checking your order..."):
            chat.append(ask(text))
        st.rerun()  # draws the answer and the changed order record

with order_side:
    mentioned = [
        order_id for entry in chat for order_id in re.findall(r"KRT-\d{6}", entry["text"]) if order_id in orders
    ]
    if mentioned:
        show_order(orders[mentioned[-1]])
    else:
        st.subheader("Order record", anchor=False)
        st.caption("Mention an order number in the chat and its details appear here.")
    if chat and st.button("Start a new chat"):
        chat.clear()
        st.rerun()
