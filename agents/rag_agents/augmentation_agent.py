def rerank_and_augment(query: str, retrieved_chunks: list) -> str:
    """
    Ranks the retrieved text chunks (acting as a re-ranker) and compiles them
    into a structured context prompt.
    """
    if not retrieved_chunks:
        return "No clinical records found matching the query in database."
        
    # Sort again by score to ensure correct order
    sorted_chunks = sorted(retrieved_chunks, key=lambda x: x["score"], reverse=True)
    
    context_runs = []
    for chunk_data in sorted_chunks:
        context_runs.append(
            f"--- CLINICAL RECORD CHUNK: Patient ID {chunk_data['patient_id']} (Name: {chunk_data['patient_name']}), Chunk #{chunk_data['chunk_index']} [Relevance: {chunk_data['score']}] ---\n"
            f"{chunk_data['chunk']}\n"
            f"--- END CHUNK ---"
        )
        
    return "\n\n".join(context_runs)
