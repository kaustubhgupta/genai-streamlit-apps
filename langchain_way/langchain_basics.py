from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage, ToolMessage
from langchain_format_tools import (
    langchain_direct_db_access,
    langchain_fetch_schema,
    langchain_query_bootcamp_materials,
)
from utility.database.sql_utilities import decode_json_value
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()

model = ChatOpenAI(model="gpt-6-luna")
gemini_model = ChatGoogleGenerativeAI(model="gemini-3.5-flash")

## Model invoke via different providers
# result_chatgpt = model.invoke("what are the features of Langchain in 20 words")
# result_gemini = gemini_model.invoke("what are the features of Langchain in 20 words")
# print("ChatGPT Response: ", result_chatgpt.content)
# print("\n\n")
# print("Gemini Response: ", result_gemini.content[0]["text"])


## Conversation History
# system_setup = SystemMessage("You are an SQL agent and expert in SQL related queries")
# conversations = []
# conversations.append(system_setup)

# while True:
#     user_query = input("Ask your question: ")
#     if user_query.lower == "exit":
#         break
#     conversations.append(HumanMessage(user_query))
#     model_answer = model.invoke(conversations)
#     conversations.append(AIMessage(model_answer.content))
#     print(model_answer.text)


## Structured Output
# class SQLOutput(BaseModel):
#     sql: str = Field(description="The executable SQL query")
#     explanation: str = Field(description="The logical explanation of the output query")


# structure_model = model.with_structured_output(SQLOutput)
# results = structure_model.invoke(
#     "Give me query to fetch 2nd highest salary. Use window functions"
# )
# print(results.sql)
# print(results.explanation)

## Tool calling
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
messages = []
while True:
    user_input = input("Ask your question: ").strip()
    if user_input.lower() == "exit":
        break
    messages.append(HumanMessage(user_input))
    while True:
        ai_msg = model_with_tools.invoke(messages)
        messages.append(AIMessage(ai_msg.content))

        if not ai_msg.tool_calls:
            break

        for tool_call in ai_msg.tool_calls:
            selected_tool = ALL_TOOLS_MAPPINGS[tool_call["name"]]
            tool_output = selected_tool.invoke(tool_call["args"])
            print(f"Using tool: {tool_call['name']} using args: {tool_call['args']}")
            messages.append(
                ToolMessage(content=str(tool_output), tool_call_id=tool_call["id"])
            )

    print(ai_msg.text)
