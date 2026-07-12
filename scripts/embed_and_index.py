import json
import os
import numpy as np
try:
    from sentence_transformers import SentenceTransformer
    import faiss
except ImportError:
    print("Please install required packages: pip install sentence-transformers faiss-cpu")
    exit(1)

def main():
    chunks_file = 'data/rag_corpus/chunks/chunks.jsonl'
    index_file = 'data/rag_corpus/embeddings/faiss_index.bin'
    lookup_file = 'data/rag_corpus/embeddings/chunk_lookup.json'
    
    if not os.path.exists(chunks_file):
        print(f"Chunks file not found: {chunks_file}")
        print("Run scripts/chunker.py first.")
        return
        
    os.makedirs(os.path.dirname(index_file), exist_ok=True)
    
    # Load chunks
    chunks = []
    texts_to_embed = []
    
    with open(chunks_file, 'r', encoding='utf-8') as f:
        for line in f:
            chunk = json.loads(line.strip())
            chunks.append(chunk)
            # Embed the section title and the text together for better context
            texts_to_embed.append(f"{chunk['section_title']}\n{chunk['text']}")
            
    if not chunks:
        print("No chunks found to embed.")
        return
        
    print(f"Loading embedding model (all-MiniLM-L6-v2)...")
    model = SentenceTransformer('all-MiniLM-L6-v2')
    
    print(f"Embedding {len(texts_to_embed)} chunks...")
    embeddings = model.encode(texts_to_embed, show_progress_bar=True)
    
    # Convert to float32 for FAISS
    embeddings = np.array(embeddings).astype('float32')
    
    print("Building FAISS index...")
    # Using L2 distance (IndexFlatL2) - could also use inner product (IndexFlatIP) with normalized vectors
    dimension = embeddings.shape[1]
    index = faiss.IndexFlatL2(dimension)
    index.add(embeddings)
    
    # Save index
    faiss.write_index(index, index_file)
    
    # Save lookup map (index -> chunk_id)
    lookup_data = {
        i: chunk['chunk_id'] for i, chunk in enumerate(chunks)
    }
    with open(lookup_file, 'w', encoding='utf-8') as f:
        json.dump(lookup_data, f, indent=2)
        
    print(f"Successfully saved FAISS index with {index.ntotal} vectors to {index_file}")
    print(f"Saved lookup map to {lookup_file}")

if __name__ == "__main__":
    main()
