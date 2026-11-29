import sys
from pathlib import Path

# Add application directory to Python path
BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from langchain_openai import OpenAIEmbeddings
from langchain_chroma import Chroma
from dotenv import load_dotenv

# Load environment variables
load_dotenv(BASE_DIR / ".env")

embeddings = OpenAIEmbeddings(model="text-embedding-3-large", dimensions=500)

CHROMA_PATH = BASE_DIR / "chroma_langchain_db"


vector_store = Chroma(
    collection_name="langchain_chroma",
    embedding_function=embeddings,
    persist_directory=str(CHROMA_PATH),
)

print(vector_store.similarity_search("what is an Kaddu", k=1))
