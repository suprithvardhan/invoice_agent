import os
import json
import datetime

# Robust import block to handle different LangChain version locations
try:
    from langchain_text_splitters import RecursiveCharacterTextSplitter
except ImportError:
    try:
        from langchain.text_splitter import RecursiveCharacterTextSplitter
    except ImportError:
        # Custom basic text splitter fallback in case both packages are missing
        class RecursiveCharacterTextSplitter:
            def __init__(self, chunk_size=300, chunk_overlap=50):
                self.chunk_size = chunk_size
                self.chunk_overlap = chunk_overlap
            def split_text(self, text: str) -> list:
                # Basic chunking by paragraph or length
                chunks = []
                start = 0
                while start < len(text):
                    end = start + self.chunk_size
                    chunks.append(text[start:end])
                    start += self.chunk_size - self.chunk_overlap
                return chunks

INDEX_FILE = "data/indexed_summaries.json"

def index_document(patient_id: str, patient_name: str, summary_text: str) -> bool:
    """
    Chunks the patient summary using RecursiveCharacterTextSplitter and saves 
    the text chunks to the local JSON document index for vector-like querying.
    """
    os.makedirs(os.path.dirname(INDEX_FILE), exist_ok=True)
    
    # 1. Chunking using LangChain TextSplitter (or fallback helper class)
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=300,
        chunk_overlap=50
    )
    chunks = text_splitter.split_text(summary_text)
    
    # Load current index
    data = {}
    if os.path.exists(INDEX_FILE):
        try:
            with open(INDEX_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            pass
            
    # Save document summary and its chunk metadata
    data[patient_id] = {
        "patient_id": patient_id,
        "patient_name": patient_name,
        "full_summary": summary_text,
        "chunks": chunks,
        "timestamp": str(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    }
    
    try:
        with open(INDEX_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        return True
    except Exception:
        return False

def list_indexed_documents() -> list:
    """Returns a list of all indexed patient documents."""
    if not os.path.exists(INDEX_FILE):
        return []
    try:
        with open(INDEX_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return [{"patient_id": pid, "patient_name": val["patient_name"]} for pid, val in data.items()]
    except Exception:
        return []
