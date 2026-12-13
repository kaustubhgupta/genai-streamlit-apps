# GenAI Bootcamp Applications

A Streamlit workspace for exploring PostgreSQL data and working with RAG pipelines, bootcamp materials, and course-review evaluations using natural language.

The application is started from `main.py`, which registers pages from `pages/`, `langchain_way/`, and `langgraph_way/` in a single sidebar.

## Features

- **Database access:** query schemas with validated natural-language SQL, chat with PostgreSQL data, and use a tool-enabled database assistant.
- **Bootcamp RAG:** ingest PDF and text materials, search fixed or recursively chunked content, rerank results, and answer questions grounded in the bootcamp materials.
- **Evaluation:** generate golden datasets and evaluate retrieval with contextual recall and precision.
- **Course reviews:** scrape NamasteSQL course reviews, score them against satisfaction criteria, and browse PostgreSQL-backed evaluation history.
- **BMI & diet planning:** calculate a BMI category immediately, then generate and review a general diet plan in a background LangGraph workflow.
- **History:** persist chat, evaluation, and BMI input/result history in PostgreSQL schemas and tables.

## Prerequisites

- Python 3.12
- PostgreSQL
- API access for the providers used by the configured models
- A compatible browser installation if using Playwright-based course-review scraping

## Installation

1. Create and activate a virtual environment:

   ```powershell
   py -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

2. Install the Python dependencies:

   ```powershell
   py -m pip install --upgrade pip
   py -m pip install -r requirements.txt
   ```

3. Configure PostgreSQL in `database.ini`:

   ```ini
   [postgresql]
   host=localhost
   database=postgres
   user=postgres
   password=<your-password>
   ```

   The applications use this configuration for schema discovery, SQL execution, vector metadata, chat history, evaluation history, BMI planner history, and automatically created PostgreSQL history schemas/tables.

4. Create a `.env` file in the project root. A minimal configuration is:

   ```dotenv
   OPENAI_API_KEY=<your-openai-api-key>
   HF_TOKEN=<your-hugging-face-token>
   GOOGLE_API_KEY=<your-google-api-key>
   TYPESAFE_API_KEY=<your-typesafe-api-key>

   EXCLUDED_SCHEMAS=information_schema,pg_catalog,admins,bootcamp_assistant,data_chat_assistant,data_quering_assistant,database_assistant,rag_evaluator,course_reviews_evaluation,reviews
   MATERIALS_FOLDER=bootcamp_material

   OPENAI_MODEL=<your-openai-chat-model>
   OPENAI_EVAL_MODEL=<your-openai-evaluation-model>
   GEMINI_MODEL_NAME=<your-gemini-model>
   HF_MODEL=BAAI/bge-reranker-v2-m3
   OPENAI_EMBEDDING_MODEL=text-embedding-3-large
   OPENAI_EMBEDDING_DIM=500

   CHUNKING_SIZE=1000
   CHUNK_OVERLAP_SIZE=150
   CHUNK_SIZE_FILTER_THRESHOLD=500
   VECTOR_SEARCH_CHUNK_THRESHOLD=13
   KEYWORD_SEARCH_CHUNK_THRESHOLD=10
   RERANK_TOP_K=3
   NOUL_SCORE_THRESHOLD=0.7
   ```

   Keep `.env` out of source control. Do not reuse real credentials in examples or commit credential-bearing files.

## Run the Application

```powershell
streamlit run main.py
```

Open the URL printed by Streamlit, then use the sidebar to select an application.

## Navigation

The sidebar is organized into a master landing page and five application sections:

- **GenAI Bootcamp Apps** — default master page that summarizes all available sections.
- **Database & Assistants** — Database Querying, Data Chat, Database Assistant, and Bootcamp Assistant.
- **Ingestion, Evaluation & Reviews** — Ingestion Manager, RAG Evaluator, and Course Reviews Deep Dive.
- **LangChain** — LangChain Tool Assistant.
- **Agents** — Agents with Human-in-the-Loop.
- **LangGraph** — BMI & Diet Planner.

The Agents page uses `conversations.db` to persist each agent session and its
conversation history. Create or resume sessions from the sidebar. When a tool
requires human approval, review its name and arguments, then approve or reject
each request before the agent continues.

Each application section has its own landing page describing the apps in that section.

## RAG Data

- Put source PDF and text files in `bootcamp_material/`.
- Ingested documents and embeddings are stored in the local ChromaDB directory `chroma/`.
- Golden datasets are written to `golden_dataset/`.
- The `langchain_way/` directory contains separate LangChain examples and uses `chroma_langchain_db/`.

Run the optional MCP server on port 8081 with:

```powershell
py mcp/server.py
```

The MCP client can then be started with:

```powershell
py mcp/client.py
```

## Available Applications

### Ingestion, Evaluation & Reviews

#### 0. Ingestion Manager

Ingest PDF and text documents using fixed or recursive chunking, de-ingest documents, generate golden datasets, and scrape NamasteSQL course reviews. The Course reviews tab lists ingested courses and review counts. Re-ingesting an existing course replaces its stored reviews and requires confirmation.

<details>
<summary>Screenshots (5)</summary>

<table>
  <tr>
    <td><img width="480" alt="Ingestion Manager screenshot 1" src="https://github.com/user-attachments/assets/8a87fe49-c4b1-42ff-af14-eba22bfd731e" /></td>
    <td><img width="480" alt="Ingestion Manager screenshot 2" src="https://github.com/user-attachments/assets/830741c6-32cd-47bf-bb85-79441b904a15" /></td>
  </tr>
  <tr>
    <td><img width="480" alt="Ingestion Manager screenshot 3" src="https://github.com/user-attachments/assets/101bbb74-fc73-4214-8537-8fdaeac1b979" /></td>
    <td><img width="480" alt="Ingestion Manager screenshot 4" src="https://github.com/user-attachments/assets/fe1f0cd7-b369-4132-bc0d-e6d30a5afcd1" /></td>
  </tr>
  <tr>
    <td colspan="2" align="center"><img width="480" alt="Ingestion Manager screenshot 5" src="https://github.com/user-attachments/assets/8cf3b7f9-288b-4730-9a43-78e4f89c0674" /></td>
  </tr>
</table>

</details>

### Database & Assistants

#### 1. Database Querying

Select a schema and tables, ask a question in plain English, generate a validated read-only SQL query, and view the results.

<details>
<summary>Screenshots (1)</summary>

<img width="959" alt="Database Querying screenshot" src="https://github.com/user-attachments/assets/80e1cd7a-d890-4cbe-a132-3a2410082448" />

</details>

#### 2. Data Chat

Select data sources and chat with your data. The application generates and executes read-only SQL when needed, while supporting follow-up questions and chat history.

<details>
<summary>Screenshots (1)</summary>

<img width="959" alt="Data Chat screenshot" src="https://github.com/user-attachments/assets/9b5f7ce5-bd0d-448b-8507-38e9f52a0099" />

</details>

#### 3. Database Assistant

Ask database questions conversationally. The assistant can call database tools to inspect schemas and retrieve results, with support for follow-up conversations and saved chats.

<details>
<summary>Screenshots (1)</summary>

<img width="959" alt="Database Assistant screenshot" src="https://github.com/user-attachments/assets/20872cb0-842a-4f18-b986-292db2d1f9e1" />

</details>

#### 4. Bootcamp Assistant

Ask questions about the GenAI Bootcamp and receive answers based on the bootcamp content. The assistant can provide follow-up answers and save chat history.

<details>
<summary>Screenshots (1)</summary>

<img width="959" alt="Bootcamp Assistant screenshot" src="https://github.com/user-attachments/assets/c16768e8-b0e5-49bd-9d1b-d3a2b2df78c6" />

</details>

### Ingestion, Evaluation & Reviews — continued

#### 5. RAG Evaluator

Evaluate retrieved context against golden datasets using contextual recall and precision. Configure the dataset, retrieval settings, evaluation thresholds, and judge model in the UI. Answer generation is not run.

<details>
<summary>Screenshots (3)</summary>

<table>
  <tr>
    <td><img width="320" alt="RAG Evaluator screenshot 1" src="https://github.com/user-attachments/assets/aa8f47f7-27c2-4e02-9718-078fc434f5a2" /></td>
    <td><img width="320" alt="RAG Evaluator screenshot 2" src="https://github.com/user-attachments/assets/341ab251-99da-4336-84db-2a6088d9d7d2" /></td>
    <td><img width="320" alt="RAG Evaluator screenshot 3" src="https://github.com/user-attachments/assets/6894c529-a642-435c-9ca6-a4f07d1b4d92" /></td>
  </tr>
</table>

</details>

#### 6. Course Reviews Deep Dive

Evaluate ingested course reviews across satisfaction criteria, compare overall and criterion-level 0–5 scores, inspect matching reviews, and browse saved PostgreSQL evaluation history.

<details>
<summary>Screenshots (3)</summary>

<table>
  <tr>
    <td><img width="320" alt="Course Reviews Deep Dive screenshot 1" src="https://github.com/user-attachments/assets/8d19525f-e0e1-40ed-9e7f-21f33a5781e8" /></td>
    <td><img width="320" alt="Course Reviews Deep Dive screenshot 2" src="https://github.com/user-attachments/assets/fff68282-27bd-417d-9674-6a83176ab6d6" /></td>
    <td><img width="320" alt="Course Reviews Deep Dive screenshot 3" src="https://github.com/user-attachments/assets/86944aaf-d24d-4f33-9cb1-719b71e67b4c" /></td>
  </tr>
</table>

</details>

### LangChain

#### LangChain Tool Assistant

Combine LangChain tool calling with PostgreSQL access and bootcamp-material retrieval. The assistant can use database schema inspection, database queries, and RAG retrieval tools based on the user's request.

#### Quiz Generator

Enter a topic to generate a five-question multiple-choice quiz. Answer all questions and submit to see your score and the correct answers. A perfect score is highlighted in green; any lower score is shown in red. Use **Clear responses** before or after submission to reset answers and score while keeping the quiz. Download the completed answers, all answer options, and score as a PDF scorecard.

### LangGraph

#### BMI & Diet Planner

Enter height in meters and weight in kilograms to see the BMI category while a LangGraph workflow generates and reviews a general one-day diet plan in the background. Inputs, BMI results, generation status, and completed plans are stored in PostgreSQL history. BMI is a screening measure, and generated plans are general information rather than medical advice.

All applications are available from the main interface and can be switched between using the sidebar.

## Utility package

Reusable application logic is grouped by responsibility under `utility/`:

- `chunking/` — document text extraction and chunk generation.
- `embeddings/` — embedding model client and embedding generation.
- `retrieval/` — vector-store access, keyword search, and reranking.
- `database/` — SQL validation, database serialization, schema filtering, and reusable PostgreSQL JSON history persistence.
- `ui/` — shared Streamlit history selectors and chat rendering components.
- `ingestion/` — document ingestion and shared course-review listing/metadata queries.
- `evaluation/` and `tools/` — evaluation workflows and tool integrations.

## Project Layout

```text
main.py                 Streamlit entry point and application navigation
pages/                  Streamlit application pages
utility/                Chunking, embeddings, retrieval, database, UI, ingestion, and evaluation helpers
mcp/                    FastMCP HTTP server and example MCP client
langchain_way/          Standalone LangChain ingestion, retrieval, and tool examples
langgraph_way/           LangGraph examples and the BMI & Diet Planner
bootcamp_material/      Source documents used for bootcamp RAG
golden_dataset/         Generated JSON golden datasets
chroma/                 Persistent ChromaDB collections for the main application
chroma_langchain_db/    Persistent ChromaDB data for the LangChain examples
database.ini            PostgreSQL connection settings
requirements.txt        Python dependencies
```