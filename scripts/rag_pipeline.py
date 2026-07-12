import json
import faiss
import numpy as np
import yaml
import os
from sentence_transformers import SentenceTransformer

class RAGPipeline:
    def __init__(self, corpus_dir='data/rag_corpus', routing_dir='data/routing'):
        self.corpus_dir = corpus_dir
        self.routing_dir = routing_dir
        
        # Load routing triggers
        self.triggers = self._load_triggers()
        
        # Load index and lookup
        index_path = os.path.join(corpus_dir, 'embeddings', 'faiss_index.bin')
        lookup_path = os.path.join(corpus_dir, 'embeddings', 'chunk_lookup.json')
        chunks_path = os.path.join(corpus_dir, 'chunks', 'chunks.jsonl')
        
        if not os.path.exists(index_path):
            raise FileNotFoundError(f"FAISS index not found at {index_path}. Run embed_and_index.py first.")
            
        print("Loading FAISS index and model...")
        self.index = faiss.read_index(index_path)
        with open(lookup_path, 'r', encoding='utf-8') as f:
            self.lookup = json.load(f)
            
        # Load the actual chunk texts to build prompts
        self.chunks = {}
        with open(chunks_path, 'r', encoding='utf-8') as f:
            for line in f:
                chunk = json.loads(line.strip())
                self.chunks[chunk['chunk_id']] = chunk
                
        self.model = SentenceTransformer('all-MiniLM-L6-v2')
        
        # Configuration
        self.similarity_threshold = 1.16  # Tuned L2 distance threshold based on eval pass 1
        self.top_k = 3

    def _load_triggers(self):
        trigger_path = os.path.join(self.routing_dir, 'trigger_phrases.yml')
        with open(trigger_path, 'r') as f:
            return yaml.safe_load(f)

    def _check_routing(self, query):
        """Check if query hits any fixed trigger phrases."""
        q_lower = query.lower().strip()
        
        # Remove punctuation for matching
        import string
        q_clean = q_lower.translate(str.maketrans('', '', string.punctuation))
        
        for intent, phrases in self.triggers.items():
            for phrase in phrases:
                if phrase.lower() in q_clean:
                    return intent
        return None

    def retrieve(self, query):
        """Retrieve top-k chunks for the query."""
        # Embed query
        q_emb = self.model.encode([query])
        q_emb = np.array(q_emb).astype('float32')
        
        # Search index
        distances, indices = self.index.search(q_emb, self.top_k)
        
        results = []
        for dist, idx in zip(distances[0], indices[0]):
            if idx != -1:  # -1 means no result found
                chunk_id = self.lookup[str(idx)]
                results.append({
                    'chunk_id': chunk_id,
                    'distance': float(dist),
                    'content': self.chunks[chunk_id]
                })
                
        return results

    def generate_prompt(self, query, retrieved_chunks):
        """Build the strict RAG prompt."""
        context_blocks = []
        for i, res in enumerate(retrieved_chunks):
            chunk = res['content']
            context_blocks.append(f"--- Document: {chunk['source_document']}, Section: {chunk['section_title']} ---\n{chunk['text']}")
            
        context_str = "\n\n".join(context_blocks)
        
        prompt = f"""You are answering a phone inquiry for Kathmandu University.
Answer ONLY using the information in the context below.
If the answer is not contained in the context, say you do not have that information and offer to connect the caller to the relevant department.
Do not guess numbers, dates, or policies that are not explicitly stated.
Keep responses short - aim for 1-3 sentences.

Context:
{context_str}

Question: {query}
Answer:"""
        return prompt

    def mock_llm_generate(self, prompt):
        """
        A mock generator. In a real system, this would call an LLM API 
        (e.g., OpenAI, Anthropic) or a local model (e.g., vLLM, llama.cpp).
        """
        return "[LLM generation goes here in production]"

    def process_query(self, query):
        """Full pipeline execution for a single query."""
        log_entry = {
            'query': query,
            'route': 'rag',
            'retrieved': [],
            'answer': '',
            'error': None
        }
        
        try:
            # 1. Routing Check
            route = self._check_routing(query)
            if route:
                log_entry['route'] = f"trigger_{route}"
                if route == 'greeting':
                    log_entry['answer'] = "Hello! How can I help you with Kathmandu University today?"
                elif route == 'goodbye':
                    log_entry['answer'] = "Thank you for calling. Goodbye!"
                elif route == 'human_handoff':
                    log_entry['answer'] = "Sure. I will transfer you to a staff member now. Please hold."
                elif route == 'repeat_request':
                    log_entry['answer'] = "[Replaying previous message]"
                return log_entry

            # 2. Retrieval
            results = self.retrieve(query)
            log_entry['retrieved'] = [{'chunk_id': r['chunk_id'], 'distance': r['distance']} for r in results]
            
            # 3. Out-of-scope check
            if not results or results[0]['distance'] > self.similarity_threshold:
                log_entry['route'] = 'out_of_scope'
                log_entry['answer'] = "I don't have that information. Let me connect you to a staff member who can help."
                return log_entry

            # 4. Prompt Generation
            prompt = self.generate_prompt(query, results)
            
            # 5. LLM Generation
            answer = self.mock_llm_generate(prompt)
            log_entry['answer'] = answer
            log_entry['prompt'] = prompt # stored for debugging
            
        except Exception as e:
            log_entry['error'] = str(e)
            log_entry['answer'] = "I'm experiencing a technical issue. Let me transfer you."
            
        return log_entry

if __name__ == "__main__":
    # Simple test
    pipeline = RAGPipeline()
    test_queries = [
        "hello there",
        "how much is the hostel fee?",
        "what is the meaning of life?",
        "when is the admission deadline for engineering?"
    ]
    
    for q in test_queries:
        print(f"\\nQuery: {q}")
        res = pipeline.process_query(q)
        print(f"Route: {res['route']}")
        if res['retrieved']:
            print(f"Top chunk distance: {res['retrieved'][0]['distance']:.4f}")
        print(f"Answer: {res['answer']}")
