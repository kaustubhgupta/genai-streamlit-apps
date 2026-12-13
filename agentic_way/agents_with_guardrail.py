import asyncio
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from agents import Agent, Runner
from agents.extensions.memory import AdvancedSQLiteSession
from agents.decorators import input_guardrail, output_guardrail
from agents import (
    GuardrailFunctionOutput,
    OutputGuardrailTripwireTriggered,
    InputGuardrailTripwireTriggered,
)
from guardrails import GuardrailAgent, JsonString, GuardrailTripwireTriggered

CONVERSATIONS_DB_PATH = Path(__file__).resolve().parents[1] / "conversations.db"


@output_guardrail
def unsafe_delete(ctx, agent, input):
    unsafe = False
    if "delete" in input.lower():
        unsafe = True
    return GuardrailFunctionOutput(
        output_info={"is_unsafe_delete": unsafe}, tripwire_triggered=unsafe
    )


@input_guardrail
def no_emails(ctx, agent, input):
    email = False
    if "@" in input[-1]["content"].lower():
        email = True
    return GuardrailFunctionOutput(
        output_info={"has_email": email}, tripwire_triggered=email
    )


session = AdvancedSQLiteSession(
    session_id="session_n",
    db_path=CONVERSATIONS_DB_PATH,
    create_tables=True,
)


main_agent = Agent(
    name="Papu Agent",
    model="gpt-6-luna",
    instructions="You are expert SQL related queries",
    output_guardrails=[unsafe_delete],
    input_guardrails=[no_emails],
)

config_guard_agent = GuardrailAgent(
    config=JsonString(Path("agentic_way/guardrails_config.json").read_text()),
    name="Guarded Agent",
)


async def main():

    while True:
        try:
            u_input = input("Ask your question: ")
            if u_input == "exit":
                break
            results = await Runner.run(
                starting_agent=main_agent, input=u_input, session=session
            )
            print(results.final_output)
        except OutputGuardrailTripwireTriggered as exc:
            print("Agent Attempting to give delete SQLs! Not allowed")
        except InputGuardrailTripwireTriggered as exc:
            print("User attempting to give email address! Not allowed")


async def config_guardrail():
    while True:
        try:
            u_input = input("Ask your question: ")
            if u_input == "exit":
                break
            results = await Runner.run(
                starting_agent=config_guard_agent, input=u_input, session=session
            )
            print(results.final_output)
        except OutputGuardrailTripwireTriggered as exc:
            print("Agent Attempting to give delete SQLs! Not allowed")
        except InputGuardrailTripwireTriggered as exc:
            print("User attempting to give email address! Not allowed")


if __name__ == "__main__":
    asyncio.run(config_guardrail())
