import asyncio
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from agents import Agent, Runner
from agents.extensions.memory import AdvancedSQLiteSession
from agentic_way.agents_tools import (
    agentic_direct_db_access,
    agentic_fetch_schema,
    agentic_query_bootcamp_materials,
)

CONVERSATIONS_DB_PATH = Path(__file__).resolve().parents[1] / "conversations.db"


def create_agent_session(session_id: str) -> AdvancedSQLiteSession:
    """Create a persistent SDK session backed by the app's conversation database."""
    return AdvancedSQLiteSession(
        session_id=session_id,
        db_path=CONVERSATIONS_DB_PATH,
        create_tables=True,
    )


sql_agent = Agent(
    name="SQL Agent",
    model="gpt-5.6-luna",
    tools=[agentic_direct_db_access, agentic_fetch_schema],
    instructions="You are SQL agent and you can answer questions related to SQL and it's queries. You will be able to use tools when required. Do not answer anything unrelated to SQL queries or DB Calls",
)

bootcamp_agent = Agent(
    name="Bootcamp Agent",
    model="gpt-5.6-luna",
    tools=[agentic_query_bootcamp_materials],
    instructions="You are bootcamp agent and you can answer questions related to AI Engineering bootcamp conducted by Ankit in NamasteSQL platform. You will be able to use tools when required. You have access to bootcamp materials, session summary and all teachings summaries",
)

main_agent = Agent(
    name="Papu Agent",
    model="gpt-6-luna",
    instructions="You are the orchestrator agent and have the ability to use other subagents to answer query. You have two subagents which are expert in either SQL related queries, running them against DB. Other agent is expert in AI Enigneering bootcamp queries and has access to materials as well. Redirect queries accordingly and any other query not related to these should not be answered",
    tools=[
        sql_agent.as_tool(
            tool_name="SQL_Helper",
            tool_description="Route queries related to SQL, Postgress, or executing a DB command here.",
        ),
        bootcamp_agent.as_tool(
            tool_name="Bootcamp_Helper",
            tool_description="Route queries related to bootcamp and questions around AI Engineering",
        ),
    ],
)

## Handoff version
# main_agent = Agent(
#     name="Papu Agent",
#     model="gpt-6-luna",
#     instructions="You are the orchestrator agent and have the ability to use other subagents to answer query",
#     handoffs=[sql_agent, bootcamp_agent],
# )


async def main():
    session = create_agent_session("session_1")
    while True:
        u_input = input("Ask your question: ")
        if u_input == "exit":
            break
        results = await Runner.run(
            starting_agent=main_agent, input=u_input, session=session
        )
        while results.interruptions:
            state = results.to_state()
            for interruption in results.interruptions:
                print("Approval Needed for Tool: {}".format(interruption.name))
                print("Arguments to pass: {}".format(interruption.arguments))
                u_approval = input("Approved? Y/N: ")
                if u_approval.strip().lower() == "y":
                    state.approve(interruption)
                else:
                    state.reject(interruption)
            results = await Runner.run(
                starting_agent=main_agent, input=state, session=session
            )
        print(results.final_output)


if __name__ == "__main__":
    asyncio.run(main())
