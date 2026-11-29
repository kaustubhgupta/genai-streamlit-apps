import streamlit as st
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage, ToolMessage
from langchain_way.langchain_format_tools import (
    langchain_direct_db_access,
    langchain_fetch_schema,
    langchain_query_bootcamp_materials,
)
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(page_title="LangChain Tool Assistant", page_icon="🛠️")
st.title("LangChain Tool Assistant")

model = ChatOpenAI(model="gpt-6-luna")

ALL_TOOLS_MAPPINGS = {
    "langchain_fetch_schema": langchain_fetch_schema,
    "langchain_direct_db_access": langchain_direct_db_access,
    "langchain_query_bootcamp_materials": langchain_query_bootcamp_materials,
}
model_with_tools = model.bind_tools(
    [
        langchain_direct_db_access,
        langchain_fetch_schema,
        langchain_query_bootcamp_materials,
    ]
)

if "messages" not in st.session_state:
    st.session_state.messages = [
        SystemMessage(
            content="You are a helpful assistant with access to database and bootcamp material tools. Only answer questions related to database queries and bootcamp materials. For other questions, reply to user that you are not designed for that query"
        )
    ]
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
else:
    for message in st.session_state.chat_history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

user_input = st.chat_input("Ask your question")

if user_input:
    st.session_state.chat_history.append({"role": "user", "content": user_input})
    st.session_state.messages.append(HumanMessage(content=user_input))

    with st.chat_message("user"):
        st.markdown(user_input)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            while True:
                ai_msg = model_with_tools.invoke(st.session_state.messages)
                st.session_state.messages.append(AIMessage(ai_msg.content))

                if not ai_msg.tool_calls:
                    break

                for tool_call in ai_msg.tool_calls:
                    selected_tool = ALL_TOOLS_MAPPINGS[tool_call["name"]]
                    tool_output = selected_tool.invoke(tool_call["args"])

                    with st.expander(f"Using tool: {tool_call['name']}"):
                        st.json(tool_call["args"])
                        st.markdown(str(tool_output))

                    st.session_state.messages.append(
                        ToolMessage(
                            content=str(tool_output), tool_call_id=tool_call["id"]
                        )
                    )

            answer = ai_msg.text
            st.markdown(answer)

    st.session_state.chat_history.append({"role": "assistant", "content": answer})
