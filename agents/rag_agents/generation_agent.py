from agents.llm_client import get_llm
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

def generate_answer(query: str, context: str, api_key: str = None) -> str:
    """Generates a professional response based on the query and context using ChatOpenAI."""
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
        response = f"RAG Generation Agent Error: {str(e)}. (Ensure ChatOpenAI credentials are valid)."
        
    return response
