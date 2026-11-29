import streamlit as st
from pathlib import Path

st.set_page_config(
    page_title="GenAI Bootcamp Apps",
    page_icon="🏠",
)


def master_page():
    st.title("GenAI Bootcamp Apps")
    st.write(
        "Choose a section from the sidebar to explore the applications built "
        "during the GenAI Bootcamp."
    )

    st.subheader("Database & Assistants")
    st.write(
        "Explore PostgreSQL data and use conversational assistants for database "
        "questions, data analysis, and bootcamp content."
    )

    st.subheader("Ingestion, Evaluation & Reviews")
    st.write(
        "Ingest documents and course reviews, generate golden datasets, evaluate "
        "retrieval quality, and review satisfaction scores."
    )

    st.subheader("LangChain")
    st.write(
        "Run standalone LangChain examples that combine database access and "
        "bootcamp material retrieval with tool calling."
    )


def database_assistant_page():
    st.title("Database & Assistants")
    st.write(
        "This section provides tools for querying and exploring PostgreSQL data "
        "and getting help from conversational assistants.\n\n"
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


def ingestion_evaluation_page():
    st.title("Ingestion, Evaluation & Reviews")
    st.write(
        "This section manages the data and evaluation workflows used by the "
        "bootcamp applications.\n\n"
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


def langchain_page():
    st.title("LangChain")
    st.write(
        "This section contains applications built with LangChain.\n\n"
        "**LangChain Tool Assistant** — Combine LangChain tool calling with "
        "PostgreSQL access and bootcamp-material retrieval.\n\n"
        "**Quiz Generator** — Generate a multiple-choice quiz on a topic, "
        "attempt it in the app, see your score with answer feedback, and "
        "download a PDF scorecard."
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

pages_dir = Path(__file__).parent / "pages"
langchain_dir = Path(__file__).parent / "langchain_way"

database_pages = []
ingestion_pages = []
langchain_pages = []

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
        "Database & Assistants": [
            st.Page(
                database_assistant_page,
                title="Database & Assistants",
                icon="🗄️",
            ),
            *database_pages,
        ],
        "Ingestion, Evaluation & Reviews": [
            st.Page(
                ingestion_evaluation_page,
                title="Ingestion, Evaluation & Reviews",
                icon="📊",
            ),
            *ingestion_pages,
        ],
        "LangChain": [
            st.Page(
                langchain_page,
                title="LangChain",
                icon="🦜",
            ),
            *langchain_pages,
        ],
    }
)

navigation.run()
