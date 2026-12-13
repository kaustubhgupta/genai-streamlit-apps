from langgraph.graph import StateGraph, START, END
from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI
from typing import TypedDict, Literal
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

model = ChatOpenAI(model="gpt-6-luna")
gemini_model = ChatGoogleGenerativeAI(model="gemini-3.5-flash")


class ApprovalFlow(BaseModel):
    is_approved: Literal[0, 1]
    feedback: str


class BMI(TypedDict):
    h: float
    w: float
    bmi: float
    bmi_label: str
    diet_plan: str
    is_approved: int
    feedback: str
    iteration: int
    max_iteration: int


graph = StateGraph(BMI)
gemini_model_with_strc = gemini_model.with_structured_output(ApprovalFlow)


def bmi_calculate(state: BMI):
    return {"bmi": state["w"] / (state["h"] * state["h"])}


def label_bmi(state: BMI):
    label = ""
    if state["bmi"] < 20:
        label = "low bmi"
    elif state["bmi"] > 20 and state["bmi"] < 25:
        label = "normal bmi"
    else:
        label = "high bmi"
    return {"bmi_label": label}


def generate_diet_plan(state: BMI):
    context = f"""
    Based on given parameters, generate a daily diet plan
    h: {state['h']}
    w: {state['w']}
    bmi: {state['bmi']}

    For version 1, keep protien requirement low
    """

    response = model.invoke(context)
    return {"diet_plan": response.text}


def route_diet_plan(state: BMI):
    need = "no"
    if state["bmi"] > 25 or state["bmi"] < 20:
        need = "yes"
    return need


def evaluate_diet_plan(state: BMI):
    bmi = state["bmi"]
    diet_plan = state["diet_plan"]

    prompt = f"""
    Based on following criteria and BMI value evalaute the given diet plan.
    criteria : 
    1- There should be enough protien for the diet
    2- There should be enough fibre
    3- calroied should not be very high

    bmi : {bmi}
    diet plan : {diet_plan}

    return 1 if the plan is good else return 0. Also privide feeback.
    """
    reponse = gemini_model_with_strc.invoke(input=prompt)
    return {"is_approved": reponse.is_approved, "feedback": reponse.feedback}


def optimize_route(state: BMI):
    if state["is_approved"] == 1 or state["iteration"] >= state["max_iteration"]:
        return "no"
    else:
        return "yes"


def optimize_diet(state: BMI):
    prompt = f"""
    Based on below bmi , original diet plan and feedback, provide the updated optimized diet plan
    bmi : {state['bmi']}
    original diet plan : {state['diet_plan']}
    feedback : {state['feedback']}
    """

    response = model.invoke(input=prompt)

    return {"diet_plan": response.text, "iteration": state["iteration"] + 1}


graph.add_node("bmi_cal", bmi_calculate)
graph.add_node("bmi_label", label_bmi)
graph.add_node("diet_plan", generate_diet_plan)
graph.add_node("evaluate_diet_plan", evaluate_diet_plan)
graph.add_node("optimize_diet", optimize_diet)

graph.add_edge(START, "bmi_cal")
graph.add_edge("bmi_cal", "bmi_label")
graph.add_conditional_edges("bmi_cal", route_diet_plan, {"yes": "diet_plan", "no": END})
graph.add_edge("diet_plan", "evaluate_diet_plan")
graph.add_conditional_edges(
    "evaluate_diet_plan", optimize_route, {"yes": "optimize_diet", "no": END}
)
graph.add_edge("optimize_diet", "evaluate_diet_plan")
graph.add_edge("bmi_label", END)

agent = graph.compile()
agent.get_graph().draw_png("graph.png")

initial_state = {"h": 1.8, "w": 142, "iteration": 1, "max_iteration": 3}

final_state = agent.invoke(initial_state)
print(final_state)
