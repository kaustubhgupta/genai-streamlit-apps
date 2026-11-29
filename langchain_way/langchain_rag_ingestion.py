import sys
from pathlib import Path

# Add application directory to Python path
BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from langchain_pymupdf4llm import PyMuPDF4LLMLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings
from dotenv import load_dotenv

# Load environment variables
load_dotenv(BASE_DIR / ".env")

# 1. Define relative PDF path
PDF_PATH = (
    BASE_DIR / "bootcamp_material" / "3_Conversation_History_and_Structured_Output.pdf"
)

if not PDF_PATH.is_file():
    raise FileNotFoundError(f"PDF not found: {PDF_PATH}")

print(f"Loading PDF: {PDF_PATH.relative_to(BASE_DIR)}")

# 2. Initialize embeddings
embeddings = OpenAIEmbeddings(model="text-embedding-3-large", dimensions=500)

# 3. Load PDF
loader = PyMuPDF4LLMLoader(str(PDF_PATH), mode="single")

docs = loader.load()
print(f"Loaded {len(docs)} documents")

# 4. Split documents into chunks
splitter = RecursiveCharacterTextSplitter(chunk_size=400, chunk_overlap=100)

chunks = splitter.split_documents(docs)
print(f"Generated {len(chunks)} chunks")

# 5. Initialize ChromaDB
CHROMA_PATH = BASE_DIR / "chroma_langchain_db"

vector_store = Chroma(
    collection_name="langchain_chroma",
    embedding_function=embeddings,
    persist_directory=str(CHROMA_PATH),
)

# 6. Store documents
vector_store.add_documents(chunks)

print(f"Successfully stored {len(chunks)} chunks in ChromaDB!")
print(f"ChromaDB location: {CHROMA_PATH.relative_to(BASE_DIR)}")
