import streamlit as st
from pathlib import Path

st.set_page_config(
    page_title="GenAI Bootcamp Apps",
    page_icon="🏠",
)


def master_page():
    st.title("GenAI Bootcamp Apps")
    st.write(
        "Choose an application from the sidebar to explore the tools built "
        "during the GenAI Bootcamp."
    )

    st.subheader("Database & Assistants")
    st.write(
        "**Database Querying** — Select a schema and tables, ask for an answer "
        "in plain English, generate a validated read-only SQL query, and view "
        "the results.\n\n"
        "**Data Chat** — Select data sources and chat with them using generated "
        "read-only SQL when needed, follow-up questions, and chat history.\n\n"
        "**Database Assistant** — Ask database questions conversationally. The "
        "assistant can inspect schemas, retrieve results, use calendar tools, "
        "and save chat history.\n\n"
        "**Bootcamp Assistant** — Ask questions about the GenAI Bootcamp and "
        "receive answers grounded in the ingested bootcamp content."
    )

    st.subheader("Ingestion, Evaluation & Reviews")
    st.write(
        "**Ingestion Manager** — Ingest PDF and text documents using fixed or "
        "recursive chunking, de-ingest documents, generate golden datasets, and "
        "scrape or re-ingest NamasteSQL course reviews.\n\n"
        "**RAG Evaluator** — Evaluate retrieved context against golden datasets "
        "using contextual recall and precision, with configurable retrieval "
        "settings and judge models.\n\n"
        "**Course Reviews Deep Dive** — Evaluate ingested course reviews across "
        "satisfaction criteria, compare 0–5 scores, inspect matching reviews, "
        "and browse saved PostgreSQL evaluation history."
    )

    st.subheader("LangChain")
    st.write(
        "**LangChain Tool Assistant** — Combine LangChain tool calling with "
        "PostgreSQL access and bootcamp-material retrieval.\n\n"
        "**Quiz Generator** — Generate a multiple-choice quiz on a topic, "
        "attempt it in the app, see your score with answer feedback, and "
        "download a PDF scorecard."
    )

    st.subheader("Agents")
    st.write(
        "**Agents with Human-in-the-Loop** — Chat with the SQL and bootcamp "
        "agents, review requested tool calls and arguments, then approve or "
        "reject each call before the agent continues. Conversations are stored "
        "in the local conversations database and can be resumed from the sidebar."
    )

    st.subheader("LangGraph")
    st.write(
        "**BMI & Diet Planner** — Calculate a BMI category immediately while "
        "a LangGraph workflow generates and reviews a general diet plan in the "
        "background. BMI inputs and results are saved to PostgreSQL history."
    )


DATABASE_PAGE_NAMES = {
    "data_querying.py": "Database Querying",
    "data_chating.py": "Data Chat",
    "database_assisstant.py": "Database Assistant",
    "bootcamp_assistant.py": "Bootcamp Assistant",
}

DATABASE_PAGE_ORDER = [
    "data_querying.py",
    "data_chating.py",
    "database_assisstant.py",
    "bootcamp_assistant.py",
]

INGESTION_PAGE_NAMES = {
    "ingestion_manager.py": "Ingestion Manager",
    "rag_evaluator.py": "RAG Evaluator",
    "reviews_deepdive.py": "Course Reviews Deep Dive",
}

INGESTION_PAGE_ORDER = [
    "ingestion_manager.py",
    "rag_evaluator.py",
    "reviews_deepdive.py",
]

LANGCHAIN_PAGE_NAMES = {
    "langchain_format_tool_assistant.py": "LangChain Tool Assistant",
    "quiz_generation.py": "Quiz Generator",
}

LANGCHAIN_PAGE_ORDER = [
    "langchain_format_tool_assistant.py",
    "quiz_generation.py",
]

AGENTS_PAGE_NAMES = {
    "agents_with_hitl.py": "Agents with Human-in-the-Loop",
}

AGENTS_PAGE_ORDER = [
    "agents_with_hitl.py",
]

LANGGRAPH_PAGE_NAMES = {
    "bmi_diet_app.py": "BMI & Diet Planner",
}

LANGGRAPH_PAGE_ORDER = [
    "bmi_diet_app.py",
]

pages_dir = Path(__file__).parent / "pages"
langchain_dir = Path(__file__).parent / "langchain_way"
langgraph_dir = Path(__file__).parent / "langgraph_way"

database_pages = []
ingestion_pages = []
langchain_pages = []
agents_pages = []
langgraph_pages = []

for page_name in DATABASE_PAGE_ORDER:
    page_path = pages_dir / page_name

    if page_path.exists():
        database_pages.append(
            st.Page(
                str(page_path),
                title=DATABASE_PAGE_NAMES.get(
                    page_name,
                    page_path.stem.replace("_", " ").title(),
                ),
            )
        )

for page_name in INGESTION_PAGE_ORDER:
    page_path = pages_dir / page_name

    if page_path.exists():
        ingestion_pages.append(
            st.Page(
                str(page_path),
                title=INGESTION_PAGE_NAMES.get(
                    page_name,
                    page_path.stem.replace("_", " ").title(),
                ),
            )
        )

for page_name in LANGCHAIN_PAGE_ORDER:
    page_path = langchain_dir / page_name

    if page_path.exists():
        langchain_pages.append(
            st.Page(
                str(page_path),
                title=LANGCHAIN_PAGE_NAMES.get(
                    page_name,
                    page_path.stem.replace("_", " ").title(),
                ),
            )
        )

for page_name in AGENTS_PAGE_ORDER:
    page_path = pages_dir / page_name

    if page_path.exists():
        agents_pages.append(
            st.Page(
                str(page_path),
                title=AGENTS_PAGE_NAMES.get(
                    page_name,
                    page_path.stem.replace("_", " ").title(),
                ),
            )
        )

for page_name in LANGGRAPH_PAGE_ORDER:
    page_path = langgraph_dir / page_name

    if page_path.exists():
        langgraph_pages.append(
            st.Page(
                str(page_path),
                title=LANGGRAPH_PAGE_NAMES.get(
                    page_name,
                    page_path.stem.replace("_", " ").title(),
                ),
            )
        )

navigation = st.navigation(
    {
        "GenAI Bootcamp Apps": [
            st.Page(
                master_page,
                title="GenAI Bootcamp Apps",
                icon="🏠",
                default=True,
            ),
        ],
        "Database & Assistants": database_pages,
        "Ingestion, Evaluation & Reviews": ingestion_pages,
        "LangChain": langchain_pages,
        "Agents": agents_pages,
        "LangGraph": langgraph_pages,
    }
)

navigation.run()
