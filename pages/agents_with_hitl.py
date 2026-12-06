import asyncio
import json
import sqlite3
import uuid
from datetime import datetime

import streamlit as st

from agentic_way.agents_with_hitl_core import (
    CONVERSATIONS_DB_PATH,
    Runner,
    create_agent_session,
    main_agent,
)
from utility.ui.page_utilities import render_history_selector

st.set_page_config(
    page_title="Agents with Human-in-the-Loop",
    page_icon=":robot_face:",
    layout="wide",
)
st.title("Agents with Human-in-the-Loop")
st.caption(
    "Tool calls that require review pause here. Inspect the requested action "
    "and choose to approve or reject it before the agent continues."
)


def run_async(coroutine):
    loop = st.session_state.get("agents_event_loop")
    if loop is None or loop.is_closed():
        loop = asyncio.new_event_loop()
        st.session_state["agents_event_loop"] = loop
    return loop.run_until_complete(coroutine)


def list_sessions():
    with sqlite3.connect(CONVERSATIONS_DB_PATH) as connection:
        rows = connection.execute("""
            SELECT session_id, created_at, updated_at
            FROM agent_sessions
            ORDER BY updated_at DESC, created_at DESC
            """).fetchall()
    sessions = []
    for session_id, created_at, updated_at in rows:
        latest_question = ""
        try:
            items = load_items(session_id)
            latest_question = next(
                (
                    extract_message_text(item.get("content"))
                    for item in reversed(items)
                    if isinstance(item, dict) and item.get("role") == "user"
                ),
                "",
            )
        except Exception:
            pass
        sessions.append(
            {
                "id": session_id,
                "created_at": created_at,
                "updated_at": updated_at,
                "latest_question": latest_question,
            }
        )
    sessions.sort(
        key=lambda item: parse_session_timestamp(
            item["updated_at"] or item["created_at"]
        ),
        reverse=True,
    )
    return sessions


def create_new_session():
    session_id = str(uuid.uuid4())
    session = create_agent_session(session_id)
    session.close()
    with sqlite3.connect(CONVERSATIONS_DB_PATH) as connection:
        connection.execute(
            "INSERT OR IGNORE INTO agent_sessions (session_id) VALUES (?)",
            (session_id,),
        )
    st.session_state["agents_selected_session_id"] = session_id
    st.session_state["agents_history_selection"] = session_id


def ensure_session_store():
    with sqlite3.connect(CONVERSATIONS_DB_PATH) as connection:
        table_exists = connection.execute("""
            SELECT 1
            FROM sqlite_master
            WHERE type = 'table' AND name = 'agent_sessions'
            """).fetchone()
    if not table_exists:
        create_new_session()


def load_items(session_id):
    session = create_agent_session(session_id)
    try:
        return run_async(session.get_items())
    finally:
        session.close()


def extract_message_text(content):
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts = [
            part.get("text", "")
            for part in content
            if isinstance(part, dict)
            and part.get("type") in ("input_text", "output_text", "text")
        ]
        return "\n".join(part for part in parts if part).strip()
    return ""


def parse_session_timestamp(value):
    if isinstance(value, datetime):
        return value
    if not value:
        return datetime.min
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return datetime.min


def render_transcript(items):
    rendered = False
    for item in items:
        if not isinstance(item, dict) or item.get("role") not in ("user", "assistant"):
            continue
        text = extract_message_text(item.get("content"))
        if not text:
            continue
        with st.chat_message(item["role"]):
            st.markdown(text)
        rendered = True
    if not rendered:
        st.info("This session is new. Ask a question to get started.")


@st.dialog("Approval required")
def show_approval_dialog(selected_session_id, pending_run, pending_runs):
    st.warning(
        "The agent is paused until you decide on every requested tool call. "
        "Rejecting a call prevents that tool from running."
    )
    decisions = []
    for index, interruption in enumerate(pending_run["interruptions"]):
        with st.expander(f"Tool call: {interruption.name}", expanded=True):
            st.code(
                json.dumps(
                    interruption.arguments, indent=2, ensure_ascii=False, default=str
                ),
                language="json",
            )
            decisions.append(
                st.radio(
                    "Decision",
                    ("Approve", "Reject"),
                    key=(
                        f"agents_approval_{selected_session_id}_"
                        f"{pending_run['approval_id']}_{index}"
                    ),
                    horizontal=True,
                    index=None,
                )
            )

    if st.button("Submit decisions", type="primary"):
        if any(decision not in ("Approve", "Reject") for decision in decisions):
            st.error("Choose approve or reject for each tool call.")
            return

        with st.spinner("Resuming the agent..."):
            try:
                for interruption, decision in zip(
                    pending_run["interruptions"], decisions
                ):
                    if decision == "Approve":
                        pending_run["state"].approve(interruption)
                    else:
                        pending_run["state"].reject(interruption)

                session = create_agent_session(selected_session_id)
                try:
                    results = run_async(
                        Runner.run(
                            starting_agent=main_agent,
                            input=pending_run["state"],
                            session=session,
                        )
                    )
                finally:
                    session.close()

                if results.interruptions:
                    pending_runs[selected_session_id] = {
                        "state": results.to_state(),
                        "interruptions": results.interruptions,
                        "approval_id": uuid.uuid4().hex,
                    }
                else:
                    del pending_runs[selected_session_id]
                st.rerun()
            except Exception as exc:
                st.error(f"Could not resume the agent run: {exc}")


if "agents_pending_runs" not in st.session_state:
    st.session_state["agents_pending_runs"] = {}

try:
    ensure_session_store()
    sessions = list_sessions()
except sqlite3.Error as exc:
    st.error(f"Could not load agent sessions from the conversations database: {exc}")
    st.stop()

if not sessions:
    create_new_session()
    try:
        sessions = list_sessions()
    except sqlite3.Error as exc:
        st.error(f"Could not create an agent session: {exc}")
        st.stop()

session_ids = [item["id"] for item in sessions]
history_selection = st.session_state.get("agents_history_selection")
if history_selection in session_ids:
    selected_session_id = history_selection
else:
    selected_session_id = st.session_state.get("agents_selected_session_id")
    if selected_session_id not in session_ids:
        selected_session_id = session_ids[0]
    st.session_state["agents_history_selection"] = selected_session_id
st.session_state["agents_selected_session_id"] = selected_session_id

with st.sidebar:
    st.header("Conversations")
    st.button("New session", on_click=create_new_session, use_container_width=True)
    render_history_selector(
        [
            {
                "id": item["id"],
                "timestamp": parse_session_timestamp(
                    item["updated_at"] or item["created_at"]
                ),
                "question": item["latest_question"] or "New session",
            }
            for item in sessions
        ],
        "agents_history_selection",
        "Previous conversations",
        "No previous conversations yet.",
    )

try:
    items = load_items(selected_session_id)
except Exception as exc:
    st.error(f"Could not load this conversation: {exc}")
    st.stop()

render_transcript(items)

pending_runs = st.session_state["agents_pending_runs"]
pending_run = pending_runs.get(selected_session_id)
if pending_run:
    show_approval_dialog(selected_session_id, pending_run, pending_runs)
else:
    user_input = st.chat_input("Ask the agents a question...")
    if user_input:
        with st.spinner("Working on your question..."):
            session = create_agent_session(selected_session_id)
            try:
                try:
                    results = run_async(
                        Runner.run(
                            starting_agent=main_agent,
                            input=user_input,
                            session=session,
                        )
                    )
                except Exception as exc:
                    st.error(f"Could not run the agents: {exc}")
                    st.stop()
            finally:
                session.close()

        if results.interruptions:
            pending_runs[selected_session_id] = {
                "state": results.to_state(),
                "interruptions": results.interruptions,
                "approval_id": uuid.uuid4().hex,
            }
        st.rerun()
