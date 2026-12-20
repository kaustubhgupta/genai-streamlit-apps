from langgraph.graph import StateGraph, START, END
from langchain_openai import ChatOpenAI
from typing import TypedDict, Literal
from pydantic import BaseModel, Field
from dotenv import load_dotenv
from pathlib import Path
import sys

# Allow imports from the application-level utility package when run as a script.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from utility.tools.pg_tools import fullload_schema, direct_db_access

load_dotenv()

model = ChatOpenAI(model="gpt-6-luna")
low_model = ChatOpenAI(model="gpt-5.6-sol")


class ValidSQLQuestion(BaseModel):
    is_valid: Literal["True", "False"]


class SQLResponse(BaseModel):
    sql_query: str
    explanation: str = Field(
        description="Keep the description user friendly and more about the SQL query thought process"
    )


class TableFormat(BaseModel):
    selected_schema: str
    table_name: str
    columns: str


class TableSelection(BaseModel):
    tables: list[TableFormat]


class SQLState(TypedDict):
    question: str
    valid_sql_question: ValidSQLQuestion
    sql_query: str
    explanation: str
    schemas: dict
    selected_tables: TableSelection
    ddl_flag: Literal["True", "False"]
    query_result: object
    final_answer: str


graph = StateGraph(SQLState)
sql_query_model = model.with_structured_output(SQLResponse)
table_selection_model = low_model.with_structured_output(TableSelection)
question_valid_model = low_model.with_structured_output(ValidSQLQuestion)


def valid_sql_question(state: SQLState):
    prompt = f"""
    Determine whether the user's request can be answered by querying data in a
    PostgreSQL database. Judge the intent of the question, not whether it is
    written as SQL. Questions about counts, lists, filters, rankings, trends,
    comparisons, or summaries of information that may be in database tables
    are valid. Reject only requests clearly unrelated to database data.

    User question: {state['question']}

    Return is_valid as exactly "True" or "False".
    """
    response = question_valid_model.invoke(prompt)
    return {"valid_sql_question": response}


def route_question(state: SQLState):
    validity = state["valid_sql_question"]
    return validity.is_valid


def fetch_schemas(state: SQLState):
    result = fullload_schema()
    return {"schemas": result}


def select_table(state: SQLState):
    prompt = f"""
    Based on the given user question and table schemas available, 
    provide the tables to be picked in order to generate the query. 
    We only need the tables in the specificed format given in pydantic.
    Do not generate the query yet.
    question: {state['question']}
    schemas: {state['schemas']}
    """
    response = table_selection_model.invoke(prompt)
    return {"selected_tables": response.tables}


def generate_query(state: SQLState):
    prompt = f"""
    Based on the user query and tables along with columns available from previous AI selection, 
    generate the query that can run in postgress
    question: {state['question']}
    selected tables with columns: {state['selected_tables']}
    """
    response = sql_query_model.invoke(prompt)
    return {"sql_query": response.sql_query, "explanation": response.explanation}


def check_query_for_ddl(state: SQLState):
    sql_query = state["sql_query"].strip()
    ddl_keywords = {
        "CREATE",
        "ALTER",
        "DROP",
        "TRUNCATE",
        "RENAME",
        "GRANT",
        "REVOKE",
        "COMMENT",
        "DELETE",
        "UPDATE",
        "MERGE",
    }

    contains_ddl = any(keyword in sql_query.upper() for keyword in ddl_keywords)

    return {"ddl_flag": "True" if contains_ddl else "False"}


def run_query(state: SQLState):
    if state["ddl_flag"] == "True":
        result = "DDL statements are not allowed. No database operation was run."
        return {"explanation": result, "query_result": state["sql_query"]}
    else:
        result = direct_db_access(state["sql_query"])
        return {"query_result": result}


def route_ddl_non_ddl_answer_type(state: SQLState):
    ddl_flag = state["ddl_flag"]
    return ddl_flag


def generate_answer_with_sql_results(state: SQLState):
    prompt = f"""
    Based on the user question, query generated, query results and explanation, 
    generate the final human facing respose. It should include following:
    1. Query results
    2. Query generated
    3. Tables used
    4. Explanation and thought process

    Information generated from all prev runs
    user question: {state['question']}
    query generated: {state['sql_query']}
    query results: {state['query_result']}
    explanation: {state['explanation']}
    tables used: {state['selected_tables']}
    """
    response = model.invoke(prompt)
    return {"final_answer": response.text}


def generate_non_sql_answer(state: SQLState):
    prompt = f"""
    Since the query constains the DDL statements that can currupt the data and
    datebase, give response to user without relying on query results. Also convey to user
    that the query engine is locked to not perform any DDL operations
    
    Information generated from all prev runs
    user question: {state['question']}
    query generated: {state['sql_query']}
    explanation: {state['explanation']}
    tables used: {state['selected_tables']}
    """
    response = low_model.invoke(prompt)
    return {"final_answer": response.text}


def reject_non_sql_question(state: SQLState):
    answer = """
    Since the question was not valid SQL query, it didn't reach LLM Query generation engine
    """
    return {"final_answer": answer}


graph.add_node("valid_sql_question", valid_sql_question)
graph.add_node("fetch_schema", fetch_schemas)
graph.add_node("select_table", select_table)
graph.add_node("generate_query", generate_query)
graph.add_node("check_query_for_ddl", check_query_for_ddl)
graph.add_node("run_query", run_query)
graph.add_node("generate_answer_with_sql_results", generate_answer_with_sql_results)
graph.add_node("generate_non_sql_answer", generate_non_sql_answer)
graph.add_node("reject_non_sql_question", reject_non_sql_question)

graph.add_edge(START, "valid_sql_question")
graph.add_conditional_edges(
    "valid_sql_question",
    route_question,
    {"True": "fetch_schema", "False": "reject_non_sql_question"},
)
graph.add_edge("fetch_schema", "select_table")
graph.add_edge("select_table", "generate_query")
graph.add_edge("generate_query", "check_query_for_ddl")
graph.add_conditional_edges(
    "check_query_for_ddl",
    route_ddl_non_ddl_answer_type,
    {"True": "generate_non_sql_answer", "False": "run_query"},
)
graph.add_edge("run_query", "generate_answer_with_sql_results")
graph.add_edge("generate_answer_with_sql_results", END)
graph.add_edge("generate_non_sql_answer", END)
graph.add_edge("reject_non_sql_question", END)

agent = graph.compile()
agent.get_graph().draw_png("db_query_langchain_based_graph.png")
while True:
    user_question = input("Ask your SQL related question: ").strip()
    if user_question == "exit":
        break
    initial_state = {"question": user_question}

    final_state = agent.invoke(initial_state)
    print(final_state["final_answer"])
