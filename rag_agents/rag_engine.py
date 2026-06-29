import yaml
from agents.llm_client import get_llm
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

# In-memory document repository for demonstration
INDEXED_SUMMARIES = {}

def index_discharge_summary(patient_id: str, patient_name: str, summary_text: str):
    """Indexes a generated discharge summary for RAG retrieval."""
    INDEXED_SUMMARIES[patient_id] = {
        "patient_id": patient_id,
        "patient_name": patient_name,
        "summary": summary_text
    }

def get_all_indexed_patients() -> list:
    """Returns a list of all patient summaries indexed in the system."""
    return [{"patient_id": pid, "patient_name": data["patient_name"]} for pid, data in INDEXED_SUMMARIES.items()]

def query_rag_assistant(query: str, api_key: str = None) -> str:
    """
    Retrieves relevant patient summaries and answers clinical questions.
    """
    if not INDEXED_SUMMARIES:
        return "No patient discharge summaries have been indexed yet. Please upload and process a document first."
        
    # Compile all summaries into context
    context_chunks = []
    for pid, data in INDEXED_SUMMARIES.items():
        context_chunks.append(f"--- PATIENT ID: {pid} (Name: {data['patient_name']}) ---\n{data['summary']}\n")
        
    context = "\n".join(context_chunks)
    
    llm = get_llm(temperature=0.2, api_key=api_key)
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are the Hospital discharge Q&A assistant. You are given a context of patient discharge summaries.
Your task is to answer clinician queries accurately using only the facts from the context.
If the query asks about a patient not in the database, politely state that you have no records for that patient.
Keep your answers professional, concise, and structured. Highlight key terms using Markdown.

--- INDEXED CONTEXT ---
{context}
"""),
        ("user", "Clinician Query: {query}")
    ])
    
    chain = prompt | llm | StrOutputParser()
    
    try:
        response = chain.invoke({"context": context, "query": query})
    except Exception as e:
        response = f"RAG Assistant Error: {str(e)}. (Ensure ChatOpenAI credentials are valid)."
        
    return response
