import os
import json

INDEX_FILE = "data/indexed_summaries.json"

def retrieve_documents(query: str) -> list:
    """
    Retrieves matching text chunks from the indexed summaries database based on keyword intersections.
    """
    if not os.path.exists(INDEX_FILE):
        return []
        
    try:
        with open(INDEX_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return []
        
    query_lower = query.lower()
    query_words = set(query_lower.split())
    retrieved_chunks = []
    
    # Scan through patient summaries and retrieve matching chunks
    for pid, doc in data.items():
        name = doc.get("patient_name", "")
        chunks = doc.get("chunks", [])
        
        # If chunks is empty, fall back to splitting full summary
        if not chunks:
            chunks = [doc.get("full_summary", "")]
            
        for i, chunk in enumerate(chunks):
            chunk_lower = chunk.lower()
            
            # Compute intersection score
            score = 0
            # Direct name or ID matches get heavy weight
            if pid.lower() in query_lower:
                score += 15
            if name.lower() in query_lower:
                score += 10
                
            # Keyword matches
            for word in query_words:
                if len(word) > 2 and word in chunk_lower:
                    score += 2
                    
            if score > 0:
                retrieved_chunks.append({
                    "patient_id": pid,
                    "patient_name": name,
                    "chunk": chunk,
                    "chunk_index": i,
                    "score": score
                })
                
    # Sort chunks by relevance score descending
    retrieved_chunks.sort(key=lambda x: x["score"], reverse=True)
    
    # Limit to top 5 chunks
    return retrieved_chunks[:5]
