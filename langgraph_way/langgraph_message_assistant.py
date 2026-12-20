from langgraph.graph import StateGraph, START, END, add_messages
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.prebuilt import ToolNode, tools_condition
from langchain_openai import ChatOpenAI
from langchain_core.messages import BaseMessage, HumanMessage
from typing import TypedDict, Annotated
from dotenv import load_dotenv
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from langchain_way.langchain_format_tools import (
    langchain_direct_db_access,
    langchain_fetch_schema,
    langchain_query_bootcamp_materials,
)

load_dotenv()

available_tools = [
    langchain_direct_db_access,
    langchain_fetch_schema,
    langchain_query_bootcamp_materials,
]
model = ChatOpenAI(model="gpt-6-luna")
w_tools_model = model.bind_tools(available_tools)
checkpoint = InMemorySaver()


class ChatMessages(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]


graph = StateGraph(ChatMessages)


def chat_node(state: ChatMessages):
    messages = state["messages"]
    response = w_tools_model.invoke(messages)
    return {"messages": [response]}


tool_node = ToolNode(tools=available_tools)

graph.add_node("chat_node", chat_node)
graph.add_node("tools", tool_node)

graph.add_edge(START, "chat_node")
graph.add_conditional_edges("chat_node", tools_condition)
graph.add_edge("tools", "chat_node")
graph.add_edge("chat_node", END)

agent = graph.compile(checkpointer=checkpoint)
agent.get_graph().draw_png("messaging_based_graph.png")

config = {"configurable": {"thread_id": "session_n"}}

while True:
    user_input = input("Ask your question: ").strip()
    if user_input == "exit":
        break
    initial_state = {"messages": [HumanMessage(user_input)]}
    final_state = agent.invoke(input=initial_state, config=config)
    print(final_state["messages"][-1].content[-1]["text"])
