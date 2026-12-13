import uuid
from concurrent.futures import Future, ThreadPoolExecutor
from datetime import datetime
from typing import Literal, TypedDict

import streamlit as st
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel

from utility.database.history import load_history_records, save_history_record
from utility.ui.page_utilities import format_history_timestamp, render_history_selector

load_dotenv()

st.set_page_config(page_title="BMI & Diet Planner", page_icon=":apple:", layout="wide")
st.title("BMI & Diet Planner")
st.write(
    "Enter your height and weight to see your BMI category immediately while "
    "a general diet plan is prepared in the background."
)
st.caption(
    "BMI is a screening measure, not a diagnosis. Diet plans are general "
    "information and are not a substitute for advice from a qualified clinician."
)

HISTORY_SCHEMA = "bmi_diet_planner"
HISTORY_TABLE = "bmi_history"
HISTORY_KEY = "bmi_diet_history"
HISTORY_SELECTION_KEY = "bmi_diet_history_selection"
PENDING_HISTORY_SELECTION_KEY = "bmi_diet_pending_history_selection"
RESTORED_HISTORY_KEY = "bmi_diet_restored_history"
ACTIVE_RECORD_KEY = "bmi_diet_active_record"
FUTURE_KEY = "bmi_diet_future"
CLEAR_REQUEST_KEY = "bmi_diet_clear_request"
HEIGHT_INPUT_KEY = "bmi_diet_height_m"
WEIGHT_INPUT_KEY = "bmi_diet_weight_kg"
HISTORY_COLUMNS = {
    "id": "TEXT",
    "created_at": "TIMESTAMPTZ",
    "inputs": "JSONB",
    "bmi": "TEXT",
    "bmi_label": "TEXT",
    "status": "TEXT",
    "diet_plan": "TEXT",
    "error": "TEXT",
}
NULLABLE_COLUMNS = ("diet_plan", "error")


class DietReview(BaseModel):
    is_approved: Literal[0, 1]
    feedback: str


class BMIState(TypedDict, total=False):
    height_m: float
    weight_kg: float
    bmi: float
    bmi_label: str
    diet_plan: str
    is_approved: int
    feedback: str
    iteration: int
    max_iteration: int


diet_model = ChatOpenAI(model="gpt-6-luna")
review_model = ChatOpenAI(model="gpt-5.2").with_structured_output(DietReview)


def _calculate_bmi(state: BMIState):
    return {"bmi": state["weight_kg"] / (state["height_m"] ** 2)}


def _label_bmi(state: BMIState):
    bmi = state["bmi"]
    if bmi < 20:
        label = "Low BMI"
    elif bmi < 25:
        label = "Normal BMI"
    else:
        label = "High BMI"
    return {"bmi_label": label}


def _generate_diet_plan(state: BMIState):
    prompt = f"""
    Create a balanced one-day meal plan using these details:
    Height: {state["height_m"]} meters
    Weight: {state["weight_kg"]} kilograms
    BMI: {state["bmi"]:.1f}

    Keep the protein requirement modest. Include meals and snacks with
    vegetables, fruit, fibre, and hydration. Avoid prescribing supplements,
    extreme calorie restriction, or medical treatment. Note that this is
    general information and not medical advice.
    """
    response = diet_model.invoke(prompt)
    return {"diet_plan": response.text}


def _evaluate_diet_plan(state: BMIState):
    prompt = f"""
    Evaluate this general one-day meal plan for balance, adequate fibre,
    reasonable calories, and suitability as general information. Do not
    provide medical advice.

    BMI: {state["bmi"]:.1f}
    Plan: {state["diet_plan"]}

    Approve it if it is balanced and not extreme; otherwise provide concise
    feedback for an improvement.
    """
    result = review_model.invoke(prompt)
    return {"is_approved": result.is_approved, "feedback": result.feedback}


def _optimize_route(state: BMIState):
    if state["is_approved"] == 1 or state["iteration"] >= state["max_iteration"]:
        return "done"
    return "revise"


def _optimize_diet_plan(state: BMIState):
    prompt = f"""
    Improve the following general one-day meal plan based on the reviewer
    feedback. Keep it balanced, modest in protein, and avoid extreme calorie
    restriction or medical advice.

    BMI: {state["bmi"]:.1f}
    Current plan: {state["diet_plan"]}
    Feedback: {state["feedback"]}
    """
    response = diet_model.invoke(prompt)
    return {
        "diet_plan": response.text,
        "iteration": state["iteration"] + 1,
    }


def _build_bmi_graph():
    graph = StateGraph(BMIState)
    graph.add_node("calculate_bmi", _calculate_bmi)
    graph.add_node("label_bmi", _label_bmi)
    graph.add_node("generate_diet_plan", _generate_diet_plan)
    graph.add_node("evaluate_diet_plan", _evaluate_diet_plan)
    graph.add_node("optimize_diet_plan", _optimize_diet_plan)
    graph.add_edge(START, "calculate_bmi")
    graph.add_edge("calculate_bmi", "label_bmi")
    graph.add_edge("calculate_bmi", "generate_diet_plan")
    graph.add_edge("label_bmi", END)
    graph.add_edge("generate_diet_plan", "evaluate_diet_plan")
    graph.add_conditional_edges(
        "evaluate_diet_plan",
        _optimize_route,
        {"revise": "optimize_diet_plan", "done": END},
    )
    graph.add_edge("optimize_diet_plan", "evaluate_diet_plan")
    return graph.compile()


BMI_GRAPH = _build_bmi_graph()


@st.cache_resource
def _get_executor():
    return ThreadPoolExecutor(max_workers=4, thread_name_prefix="bmi-diet")


def _load_history():
    return load_history_records(
        HISTORY_SCHEMA,
        HISTORY_TABLE,
        HISTORY_COLUMNS,
        order_by="created_at",
        nullable_columns=NULLABLE_COLUMNS,
    )


def _save_record(record):
    save_history_record(
        HISTORY_SCHEMA,
        HISTORY_TABLE,
        HISTORY_COLUMNS,
        record,
        update_columns=("inputs", "bmi", "bmi_label", "status", "diet_plan", "error"),
        nullable_columns=NULLABLE_COLUMNS,
    )


def _history_label(record):
    return (
        f'{record["bmi_label"]} — BMI {record["bmi"]} — '
        f'{format_history_timestamp(record["created_at"])}'
    )


def _clear_current_result():
    st.session_state[CLEAR_REQUEST_KEY] = True


pending_history_selection = st.session_state.pop(PENDING_HISTORY_SELECTION_KEY, None)
if pending_history_selection is not None:
    st.session_state[HISTORY_SELECTION_KEY] = pending_history_selection

if st.session_state.pop(CLEAR_REQUEST_KEY, False):
    st.session_state[HEIGHT_INPUT_KEY] = None
    st.session_state[WEIGHT_INPUT_KEY] = None
    st.session_state[HISTORY_SELECTION_KEY] = None
    st.session_state.pop(RESTORED_HISTORY_KEY, None)
    st.session_state.pop(ACTIVE_RECORD_KEY, None)
    st.session_state.pop(FUTURE_KEY, None)


if HISTORY_KEY not in st.session_state:
    try:
        st.session_state[HISTORY_KEY] = _load_history()
    except Exception as exc:
        st.session_state[HISTORY_KEY] = []
        st.warning(f"Could not load BMI history from PostgreSQL: {exc}")

with st.sidebar:
    st.subheader("BMI history")
    selected_record_id = render_history_selector(
        st.session_state[HISTORY_KEY],
        HISTORY_SELECTION_KEY,
        "Previous BMI checks",
        "No saved BMI checks yet.",
        format_func=_history_label,
        reverse=False,
    )

selected_record = next(
    (
        record
        for record in st.session_state[HISTORY_KEY]
        if record["id"] == selected_record_id
    ),
    None,
)

if selected_record is None:
    st.session_state.pop(RESTORED_HISTORY_KEY, None)
elif selected_record["id"] != st.session_state.get(RESTORED_HISTORY_KEY):
    st.session_state[HEIGHT_INPUT_KEY] = selected_record["inputs"]["height_m"]
    st.session_state[WEIGHT_INPUT_KEY] = selected_record["inputs"]["weight_kg"]
    st.session_state[RESTORED_HISTORY_KEY] = selected_record["id"]

active_record_id = st.session_state.get(ACTIVE_RECORD_KEY)
active_record = next(
    (
        record
        for record in st.session_state[HISTORY_KEY]
        if record["id"] == active_record_id
    ),
    None,
)
record_to_clear = (
    selected_record
    if selected_record and selected_record["id"] != active_record_id
    else active_record
)

with st.form("bmi_input_form"):
    height_column, weight_column, clear_column = st.columns([1, 1, 0.7])
    with height_column:
        height_m = st.number_input(
            "Height (meters)",
            min_value=0.5,
            max_value=2.7,
            value=None,
            step=0.01,
            key=HEIGHT_INPUT_KEY,
        )
    with weight_column:
        weight_kg = st.number_input(
            "Weight (kilograms)",
            min_value=10.0,
            max_value=400.0,
            value=None,
            step=0.5,
            key=WEIGHT_INPUT_KEY,
        )
    with clear_column:
        if record_to_clear and record_to_clear["status"] == "Complete":
            st.form_submit_button(
                "Clear",
                key="bmi_clear_result",
                help="Clears the current view and inputs. Saved history is retained.",
                on_click=_clear_current_result,
            )
    submitted = st.form_submit_button(
        "Calculate BMI and create diet plan", type="primary"
    )

if submitted:
    if height_m is None or weight_kg is None:
        st.error("Enter both height and weight before calculating your BMI.")
    else:
        bmi_state = _calculate_bmi({"height_m": height_m, "weight_kg": weight_kg})
        bmi = bmi_state["bmi"]
        bmi_label = _label_bmi(bmi_state)["bmi_label"]
        record = {
            "id": str(uuid.uuid4()),
            "created_at": datetime.now().astimezone(),
            "inputs": {"height_m": height_m, "weight_kg": weight_kg},
            "bmi": f"{bmi:.1f}",
            "bmi_label": bmi_label,
            "status": "Generating",
            "diet_plan": None,
            "error": None,
        }
        try:
            _save_record(record)
        except Exception as exc:
            st.error(f"Could not save this BMI check to PostgreSQL: {exc}")
        else:
            st.session_state[HISTORY_KEY].insert(0, record)
            st.session_state[PENDING_HISTORY_SELECTION_KEY] = record["id"]
            st.session_state[ACTIVE_RECORD_KEY] = record["id"]
            st.session_state[FUTURE_KEY] = _get_executor().submit(
                BMI_GRAPH.invoke,
                {
                    "height_m": height_m,
                    "weight_kg": weight_kg,
                    "iteration": 1,
                    "max_iteration": 3,
                },
            )
            st.rerun()


@st.fragment(run_every="2s")
def render_active_result():
    active_id = st.session_state.get(ACTIVE_RECORD_KEY)
    record = next(
        (item for item in st.session_state[HISTORY_KEY] if item["id"] == active_id),
        None,
    )
    if not record:
        return

    st.subheader("Your BMI result")
    result_column, status_column = st.columns(2)
    with result_column:
        st.metric("BMI", record["bmi"], record["bmi_label"])
    with status_column:
        st.metric("Diet plan status", record["status"])

    future: Future | None = st.session_state.get(FUTURE_KEY)
    if record["status"] == "Generating" and future is not None and future.done():
        try:
            graph_result = future.result()
            record["diet_plan"] = graph_result["diet_plan"]
            record["status"] = "Complete"
        except Exception as exc:
            record["status"] = "Failed"
            record["error"] = str(exc)
        try:
            _save_record(record)
        except Exception as exc:
            save_error = f"Could not update PostgreSQL history: {exc}"
            record["error"] = (
                f'{record["error"]}\n{save_error}' if record["error"] else save_error
            )
        st.session_state.pop(FUTURE_KEY, None)
        st.rerun(scope="app")

    if record["status"] == "Generating":
        st.info("Your BMI label is ready. The diet plan is being generated.")
    elif record["status"] == "Complete":
        st.markdown("### General one-day diet plan")
        st.markdown(record["diet_plan"])
        if record["error"]:
            st.warning(record["error"])
    elif record["status"] == "Failed":
        st.error(f"Diet plan generation failed: {record['error']}")


if selected_record is None or selected_record["id"] == active_record_id:
    render_active_result()

if selected_record and selected_record["id"] != active_record_id:
    st.subheader("Saved BMI check")
    st.metric("BMI", selected_record["bmi"], selected_record["bmi_label"])
    st.caption(
        f'Height: {selected_record["inputs"]["height_m"]} m · '
        f'Weight: {selected_record["inputs"]["weight_kg"]} kg · '
        f'Status: {selected_record["status"]}'
    )
    if selected_record["status"] == "Complete":
        st.markdown("### General one-day diet plan")
        st.markdown(selected_record["diet_plan"])
    elif selected_record["status"] == "Failed":
        st.error(f'Diet plan generation failed: {selected_record["error"]}')
