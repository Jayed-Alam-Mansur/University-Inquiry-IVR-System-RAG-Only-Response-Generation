import os
import re
import string
import warnings
import faiss
import yaml
import json
import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

warnings.filterwarnings('ignore')

# 1. Load Data & Models
print("Loading RAG pipeline (this takes a few seconds)...")
model = SentenceTransformer('all-MiniLM-L6-v2')
index = faiss.read_index('data/rag_corpus/embeddings/faiss_index.bin')

with open('data/rag_corpus/embeddings/chunk_lookup.json', 'r') as f:
    lookup = json.load(f)

chunks = []
with open('data/rag_corpus/chunks/chunks.jsonl', 'r') as f:
    for line in f:
        chunks.append(json.loads(line.strip()))
chunk_map = {c['chunk_id']: c for c in chunks}

with open('data/routing/trigger_phrases.yml', 'r') as f:
    triggers = yaml.safe_load(f)

SIMILARITY_THRESHOLD = 1.16

# 2. Pipeline Functions
def check_routing(query):
    q_clean = query.lower().strip().translate(str.maketrans('', '', string.punctuation))
    for intent, phrases in triggers.items():
        for phrase in phrases:
            p_clean = phrase.lower().translate(str.maketrans('', '', string.punctuation))
            if p_clean in q_clean or q_clean in p_clean:
                return intent
    return None

def retrieve(query, top_k=3):
    q_emb = model.encode([query]).astype('float32')
    distances, indices = index.search(q_emb, top_k)
    results = []
    for dist, idx in zip(distances[0], indices[0]):
        if idx != -1:
            chunk_id = lookup[str(idx)]
            results.append({
                'distance': float(dist),
                'text': chunk_map[chunk_id]['text']
            })
    return results

def check_out_of_scope(results):
    return not results or results[0]['distance'] > SIMILARITY_THRESHOLD

def extract_best_answer(query, retrieved_chunks):
    all_sentences = []
    for res in retrieved_chunks:
        text = res['text'].replace('\n', ' ')
        sentences = re.split(r'(?<=[.!?])\s+(?=[A-Z])', text)
        for s in sentences:
            if len(s.strip()) > 25:
                all_sentences.append(s.strip())
    
    if not all_sentences:
        return "I don't have that information."
        
    q_emb = model.encode([query])
    s_embs = model.encode(all_sentences)
    similarities = cosine_similarity(q_emb, s_embs)[0]
    
    top_indices = np.argsort(similarities)[-2:][::-1]
    
    if similarities[top_indices[0]] < 0.3:
        return "I don't have that specific information. Let me connect you to a staff member."
        
    answer = all_sentences[top_indices[0]]
    if len(top_indices) > 1 and similarities[top_indices[1]] > 0.4:
        second = all_sentences[top_indices[1]]
        if second != answer:
            answer = answer + ' ' + second
    return answer

# 3. The actual speaking function (Mac specific)
def speak(text):
    print(f"🔊 System is speaking: \"{text}\"")
    # Clean up quotes so they don't break the bash command
    clean_text = text.replace('\"', '').replace('\'', '')
    os.system(f'say "{clean_text}"')

# 4. Interactive loop
print("\n" + "="*50)
print("🎙️ LIVE AUDIO IVR DEMO")
print("="*50)
print("Type a question and your Mac will speak the answer out loud!")
print("Type 'exit' to quit.\n")

while True:
    query = input("📞 You ask: ")
    if query.lower() in ['exit', 'quit']:
        break
        
    route = check_routing(query)
    if route:
        responses = {
            'greeting': "Hello! Welcome to Kathmandu University's information line. How can I help you today?",
            'goodbye': "Thank you for calling Kathmandu University. Goodbye!",
            'human_handoff': "Sure, I'll transfer you to a staff member now. Please hold."
        }
        answer = responses.get(route, "How can I help you?")
    else:
        results = retrieve(query)
        if check_out_of_scope(results):
            answer = "I don't have that specific information. Would you like me to connect you to a staff member who can help?"
        else:
            answer = extract_best_answer(query, results)
            
    speak(answer)
    print()
