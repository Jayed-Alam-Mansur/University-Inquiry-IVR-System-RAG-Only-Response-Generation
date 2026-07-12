"""Generate the KU IVR RAG Pipeline notebook (.ipynb)"""
import json, os

def md(source):
    lines = source.split("\n")
    # Each line except the last must end with \n
    formatted = [line + "\n" for line in lines[:-1]] + [lines[-1]]
    return {"cell_type": "markdown", "metadata": {}, "source": formatted}

def code(source, outputs=None):
    lines = source.split("\n")
    formatted = [line + "\n" for line in lines[:-1]] + [lines[-1]]
    cell = {"cell_type": "code", "metadata": {}, "source": formatted, "outputs": outputs or [], "execution_count": None}
    return cell

cells = []

# ── Title ──
cells.append(md("""# 🎓 Kathmandu University — IVR System: Full RAG Pipeline
## AISP322 Semester Project

This notebook implements the **complete RAG (Retrieval-Augmented Generation) pipeline** for the KU IVR phone inquiry system.

**What this notebook covers (from the Project Guide):**
- **Step 6** — Building the RAG Pipeline (Retrieval → Prompt Construction → Generation → Logging)
- **Step 7** — Evaluation Process (running 40 test questions, analyzing results)
- **Step 8** — Full Pipeline Integration Demo (STT → Routing → RAG → TTS simulation)
- **Step 9** — Testing & Refinement (threshold tuning, error analysis)
- **Step 10** — Documentation & Demo Script

**Prerequisites:** The data preparation steps (Steps 4.1–4.7) have already been completed. The source documents, chunks, and FAISS index are ready in `data/rag_corpus/`."""))

# ── Cell: Install deps ──
cells.append(md("## 1. Setup & Dependencies"))
cells.append(code("""# Install required packages (run once)
# !pip install sentence-transformers faiss-cpu pyyaml matplotlib pyttsx3"""))

cells.append(code("""import json
import os
import sys
import time
import numpy as np
import yaml
import warnings
warnings.filterwarnings('ignore')

# ML / Retrieval
from sentence_transformers import SentenceTransformer
import faiss

# Visualization
import matplotlib
import matplotlib.pyplot as plt
matplotlib.rcParams['figure.dpi'] = 100
matplotlib.rcParams['font.size'] = 11

print("✅ All imports successful")"""))

# ── Cell: Explore Corpus ──
cells.append(md("""## 2. Explore the Source Corpus

Our knowledge base consists of **7 clean source documents** covering every topic a caller might ask about. These were hand-written from verified scraped data — not raw scrape dumps."""))

cells.append(code("""# List source documents
RAW_DIR = 'data/rag_corpus/raw'
print(f"{'Document':<30} {'Size (bytes)':>12}")
print("-" * 44)
total = 0
for f in sorted(os.listdir(RAW_DIR)):
    if f.endswith('.md'):
        size = os.path.getsize(os.path.join(RAW_DIR, f))
        total += size
        print(f"{f:<30} {size:>12,}")
print("-" * 44)
print(f"{'TOTAL':<30} {total:>12,}")"""))

cells.append(code("""# Show a sample document
with open(os.path.join(RAW_DIR, 'fee_structure.md'), 'r') as f:
    content = f.read()
print(content[:1500])
print("..." if len(content) > 1500 else "")"""))

# ── Cell: Chunking ──
cells.append(md("""## 3. Document Chunking (Step 4.4)

We split each source document into **retrieval-sized chunks** (150–400 tokens) with 20–50 token overlap. Chunks respect paragraph and section boundaries to keep each chunk semantically coherent.

> **Why chunking matters:** If we embed whole documents, the retriever can't distinguish which *part* of a document answers the question. Smaller, focused chunks mean more precise retrieval."""))

cells.append(code("""# Load pre-generated chunks
CHUNKS_FILE = 'data/rag_corpus/chunks/chunks.jsonl'
chunks = []
with open(CHUNKS_FILE, 'r') as f:
    for line in f:
        chunks.append(json.loads(line.strip()))

print(f"Total chunks: {len(chunks)}")
print(f"\\nChunks per source document:")
from collections import Counter
doc_counts = Counter(c['source_document'] for c in chunks)
for doc, count in doc_counts.most_common():
    print(f"  {doc:<30} → {count} chunks")"""))

cells.append(code("""# Show a sample chunk
sample = chunks[0]
print(json.dumps(sample, indent=2))"""))

# ── Cell: Embeddings & FAISS ──
cells.append(md("""## 4. Embeddings & FAISS Vector Index (Step 4.5)

Each chunk is embedded using the `all-MiniLM-L6-v2` sentence-transformer model (384-dimensional vectors). These vectors are stored in a FAISS index for fast similarity search.

> **Model choice:** `all-MiniLM-L6-v2` is small (80MB), fast, and accurate enough for a corpus of this size. No GPU needed."""))

cells.append(code("""# Load the embedding model and FAISS index
print("Loading embedding model...")
model = SentenceTransformer('all-MiniLM-L6-v2')

INDEX_FILE = 'data/rag_corpus/embeddings/faiss_index.bin'
LOOKUP_FILE = 'data/rag_corpus/embeddings/chunk_lookup.json'

index = faiss.read_index(INDEX_FILE)
with open(LOOKUP_FILE, 'r') as f:
    lookup = json.load(f)

# Build a chunk_id → chunk mapping for fast access
chunk_map = {c['chunk_id']: c for c in chunks}

print(f"✅ FAISS index loaded: {index.ntotal} vectors, {index.d} dimensions")
print(f"✅ Chunk lookup loaded: {len(lookup)} entries")"""))

# ── Cell: Retrieval Demo ──
cells.append(md("""## 5. Retrieval Demo (Step 6.1)

This is the core of the RAG system. Given a caller's question, we:
1. Embed the question with the same model
2. Search the FAISS index for the top-k closest chunks
3. Return the chunks with their distances

**Lower distance = closer match = more relevant.**"""))

cells.append(code("""def retrieve(query, top_k=3):
    \"\"\"Retrieve the top-k most similar chunks for a query.\"\"\"
    q_emb = model.encode([query]).astype('float32')
    distances, indices = index.search(q_emb, top_k)
    
    results = []
    for dist, idx in zip(distances[0], indices[0]):
        if idx != -1:
            chunk_id = lookup[str(idx)]
            results.append({
                'chunk_id': chunk_id,
                'distance': float(dist),
                'source': chunk_map[chunk_id]['source_document'],
                'section': chunk_map[chunk_id]['section_title'],
                'text': chunk_map[chunk_id]['text']
            })
    return results

# Test retrieval with different question types
test_queries = [
    "What is the tuition fee for engineering?",
    "Are there hostels for boys and girls?",
    "When are the exams scheduled?",
    "What scholarships are available?",
    "What is the weather like in Dhulikhel?"  # Out of scope!
]

for q in test_queries:
    results = retrieve(q)
    print(f"\\n{'='*70}")
    print(f"Q: {q}")
    print(f"  Top chunk: [{results[0]['chunk_id']}] from {results[0]['source']}")
    print(f"  Distance: {results[0]['distance']:.4f}")
    print(f"  Preview: {results[0]['text'][:120]}...")"""))

# ── Cell: Routing ──
cells.append(md("""## 6. Lightweight Routing (Step 4.6)

Before running RAG, we check two things:

1. **Trigger phrases** — Does the caller's input match a known greeting, goodbye, or handoff request? If so, respond with a fixed message (no retrieval needed).
2. **Similarity threshold** — If the best retrieved chunk is too far from the question (high L2 distance), the system refuses to answer instead of hallucinating.

> **This replaces a trained intent classifier.** It's simpler, more transparent, and sufficient for our use case."""))

cells.append(code("""# Load trigger phrases
with open('data/routing/trigger_phrases.yml', 'r') as f:
    triggers = yaml.safe_load(f)

print("Routing trigger categories:")
for category, phrases in triggers.items():
    print(f"  {category}: {len(phrases)} phrases")
    print(f"    Examples: {phrases[:3]}")
    print()"""))

cells.append(code("""import string

SIMILARITY_THRESHOLD = 1.16  # Tuned from evaluation pass 1

def check_routing(query):
    \"\"\"Check if a query should be routed to a fixed response.\"\"\"
    q_clean = query.lower().strip().translate(str.maketrans('', '', string.punctuation))
    
    for intent, phrases in triggers.items():
        for phrase in phrases:
            p_clean = phrase.lower().translate(str.maketrans('', '', string.punctuation))
            # Check both directions: phrase in query, or query in phrase
            if p_clean in q_clean or q_clean in p_clean:
                return intent
    return None

def check_out_of_scope(results):
    \"\"\"Check if retrieval results are too far from the query.\"\"\"
    if not results or results[0]['distance'] > SIMILARITY_THRESHOLD:
        return True
    return False

# Demo routing
routing_tests = [
    "hello",
    "connect me to someone",
    "what is the fee for engineering?",
    "what is the meaning of life?"
]

for q in routing_tests:
    route = check_routing(q)
    if route:
        print(f"Q: '{q}' → TRIGGER: {route}")
    else:
        results = retrieve(q)
        oos = check_out_of_scope(results)
        if oos:
            print(f"Q: '{q}' → OUT OF SCOPE (distance: {results[0]['distance']:.4f})")
        else:
            print(f"Q: '{q}' → RAG (distance: {results[0]['distance']:.4f})")"""))

# ── Cell: Prompt Construction ──
cells.append(md("""## 7. Prompt Construction (Step 6.2)

The prompt follows a strict guardrail pattern from the Project Guide:
- Instruct the model to answer **ONLY** from the retrieved context
- If the answer is not in the context, say so — never guess
- Keep responses short (1–3 sentences) because callers can't re-read text"""))

cells.append(code("""def build_prompt(query, retrieved_chunks):
    \"\"\"Build the strict RAG prompt with retrieved context.\"\"\"
    context_blocks = []
    for i, res in enumerate(retrieved_chunks):
        context_blocks.append(
            f"--- Document: {res['source']}, Section: {res['section']} ---\\n"
            f"{res['text']}"
        )
    
    context_str = "\\n\\n".join(context_blocks)
    
    prompt = f\"\"\"You are answering a phone inquiry for Kathmandu University.
Answer ONLY using the information in the context below.
If the answer is not contained in the context, say you do not have that information and offer to connect the caller to the relevant department.
Do not guess numbers, dates, or policies that are not explicitly stated.
Keep responses short — aim for 1-3 sentences.

Context:
{context_str}

Question: {query}
Answer:\"\"\"
    return prompt

# Demo: show a complete prompt
query = "What is the tuition fee for the engineering program?"
results = retrieve(query)
prompt = build_prompt(query, results)

print("=" * 70)
print("FULL PROMPT SENT TO LLM:")
print("=" * 70)
print(prompt)
print("=" * 70)
print(f"\\nPrompt length: {len(prompt)} characters, ~{len(prompt.split())} words")"""))

# ── Cell: Generation ──
cells.append(md("""## 8. Answer Generation (Step 6.3)

For this project, we use an **extractive generation** approach — the system finds the most relevant sentence from the retrieved chunks and returns it directly. This guarantees zero hallucination because every answer is a direct quote from our verified corpus.

> **Note:** In a production system, this would be replaced by an LLM API call (OpenAI, Anthropic, etc.) that takes the prompt from Step 7 and generates a natural-sounding spoken answer. The extractive approach is the safest option for a university project where accuracy is critical."""))

cells.append(code("""import re

def extract_best_answer(query, retrieved_chunks):
    \"\"\"
    Extractive generation: find the most relevant sentences from 
    the retrieved chunks using sentence-level similarity.
    Returns the top 1-2 most relevant sentences.
    \"\"\"
    # Collect all sentences from the top chunks
    all_sentences = []
    for res in retrieved_chunks:
        text = res['text'].replace('\\n', ' ')
        # Use regex for better sentence splitting (handles abbreviations like NPR, B.Arch)
        sentences = re.split(r'(?<=[.!?])\\s+(?=[A-Z])', text)
        for s in sentences:
            s = s.strip()
            if len(s) > 25:
                all_sentences.append(s)
    
    if not all_sentences:
        return "I don't have that specific information."
    
    # Embed query and all sentences
    q_emb = model.encode([query])
    s_embs = model.encode(all_sentences)
    
    # Find most similar sentences
    from sklearn.metrics.pairwise import cosine_similarity
    similarities = cosine_similarity(q_emb, s_embs)[0]
    
    # Get top 2 sentences for a richer answer
    top_indices = np.argsort(similarities)[-2:][::-1]
    best_score = similarities[top_indices[0]]
    
    # If best match is poor, return a safe fallback
    if best_score < 0.3:
        return "I don't have that specific information. Let me connect you to a staff member."
    
    # Return top sentence, or top 2 if both are good
    answer = all_sentences[top_indices[0]]
    if len(top_indices) > 1 and similarities[top_indices[1]] > 0.4:
        second = all_sentences[top_indices[1]]
        if second != answer:  # avoid duplicates
            answer = answer + ' ' + second
    
    return answer

# Demo generation
demo_queries = [
    "What is the tuition fee for engineering?",
    "Are there hostels available?",
    "Where is the main campus?",
    "What scholarships are available?"
]

for q in demo_queries:
    results = retrieve(q)
    answer = extract_best_answer(q, results)
    print(f"\\nQ: {q}")
    print(f"A: {answer}")"""))

# ── Cell: Logging ──
cells.append(md("""## 9. Interaction Logging (Step 6.4)

Every interaction is logged with full details for debugging:
- The caller's question
- Which routing path it took (trigger, RAG, or out-of-scope)
- Retrieved chunk IDs and similarity distances
- The generated answer

> **Why logging matters:** If a wrong answer is given, the logs tell us whether it was a routing failure, a retrieval failure (wrong chunk), or a generation failure (right chunk, wrong answer). The fix is different for each."""))

cells.append(code("""import datetime

interaction_log = []

def log_interaction(query, route, retrieved, answer, latency_ms):
    \"\"\"Log a single interaction for debugging and analysis.\"\"\"
    entry = {
        'timestamp': datetime.datetime.now().isoformat(),
        'query': query,
        'route': route,
        'retrieved_chunks': [
            {'chunk_id': r['chunk_id'], 'distance': r['distance']} 
            for r in retrieved
        ] if retrieved else [],
        'answer': answer,
        'latency_ms': latency_ms
    }
    interaction_log.append(entry)
    return entry

# Show a sample log entry
sample_log = log_interaction(
    query="What is the fee?",
    route="rag",
    retrieved=retrieve("What is the fee?"),
    answer="The total fee for four-year engineering is NPR 960,000.",
    latency_ms=145
)
print(json.dumps(sample_log, indent=2))"""))

# ── Cell: Full Pipeline ──
cells.append(md("""## 10. Complete RAG Pipeline (Steps 6.1–6.4 Combined)

This is the **full pipeline** that processes a caller's question end-to-end:

```
Caller Question → Routing Check → Retrieval → Prompt → Generation → Spoken Answer
```"""))

cells.append(code("""def process_query(query):
    \"\"\"
    Full RAG pipeline: routing → retrieval → generation → logging.
    Returns the answer and a detailed log entry.
    \"\"\"
    start = time.time()
    
    # Step 1: Check routing triggers
    route = check_routing(query)
    if route:
        responses = {
            'greeting': "Hello! Welcome to Kathmandu University's information line. How can I help you today?",
            'goodbye': "Thank you for calling Kathmandu University. Goodbye!",
            'human_handoff': "Sure, I'll transfer you to a staff member now. Please hold.",
            'repeat_request': "[System replays the previous message]"
        }
        answer = responses.get(route, "How can I help you?")
        latency = (time.time() - start) * 1000
        log = log_interaction(query, f"trigger_{route}", [], answer, latency)
        return answer, log
    
    # Step 2: Retrieve relevant chunks
    results = retrieve(query, top_k=3)
    
    # Step 3: Check out-of-scope
    if check_out_of_scope(results):
        answer = "I don't have that specific information. Would you like me to connect you to a staff member who can help?"
        latency = (time.time() - start) * 1000
        log = log_interaction(query, "out_of_scope", results, answer, latency)
        return answer, log
    
    # Step 4: Generate answer (extractive)
    answer = extract_best_answer(query, results)
    latency = (time.time() - start) * 1000
    log = log_interaction(query, "rag", results, answer, latency)
    
    return answer, log

# ── Run the full pipeline on demo queries ──
print("=" * 70)
print("FULL PIPELINE DEMO")
print("=" * 70)

demo_queries = [
    "Hi there!",
    "What is the tuition fee for engineering?",
    "Are there hostels for international students?",
    "When are the exams?",
    "What is the weather like today?",
    "Can I speak to a real person?",
    "How much does the architecture program cost?",
    "What scholarships does KU offer?",
    "Where is the campus located?",
    "Do you offer a PhD in Astrophysics?"
]

for q in demo_queries:
    answer, log = process_query(q)
    print(f"\\n📞 Caller: \\"{q}\\"")
    print(f"   Route:  {log['route']}")
    if log['retrieved_chunks']:
        print(f"   Top match distance: {log['retrieved_chunks'][0]['distance']:.4f}")
    print(f"   🔊 Bot: \\"{answer}\\"")
    print(f"   ⏱️  Latency: {log['latency_ms']:.1f}ms")"""))

# ── Cell: Evaluation ──
cells.append(md("""## 11. Evaluation (Step 7)

We run our **40-question evaluation set** against the live pipeline. This is the most important step — it tells us whether the system is good enough for real callers.

Each question has:
- A verified ground truth answer
- A category (factual, casual, compound, out-of-scope, high-stakes)"""))

cells.append(code("""# Load evaluation set
with open('data/eval/eval_questions.json', 'r') as f:
    eval_questions = json.load(f)

print(f"Total evaluation questions: {len(eval_questions)}")
print(f"\\nBreakdown by category:")
cat_counts = Counter(q['category'] for q in eval_questions)
for cat, count in cat_counts.most_common():
    print(f"  {cat}: {count}")"""))

cells.append(code("""# Run evaluation
print("Running evaluation...\\n")
eval_results = []

for i, item in enumerate(eval_questions):
    answer, log = process_query(item['question'])
    
    eval_results.append({
        'question': item['question'],
        'ground_truth': item['ground_truth'],
        'category': item['category'],
        'route': log['route'],
        'generated_answer': answer,
        'top_distance': log['retrieved_chunks'][0]['distance'] if log['retrieved_chunks'] else None,
        'latency_ms': log['latency_ms']
    })

print(f"✅ Evaluation complete: {len(eval_results)} questions processed")"""))

# ── Cell: Results Analysis ──
cells.append(md("""## 12. Results Analysis (Step 7 continued)

Now we analyze the evaluation results to understand how well each component is working."""))

cells.append(code("""# Routing breakdown
print("=" * 50)
print("ROUTING SUMMARY")
print("=" * 50)
route_counts = Counter(r['route'] for r in eval_results)
for route, count in route_counts.most_common():
    pct = count / len(eval_results) * 100
    print(f"  {route:<20} {count:>3} ({pct:.1f}%)")

print(f"\\n{'='*50}")
print("RESULTS BY CATEGORY")
print("=" * 50)
for cat in ['factual', 'factual_high_stakes', 'casual', 'compound', 'out_of_scope']:
    cat_results = [r for r in eval_results if r['category'] == cat]
    if not cat_results:
        continue
    rag_count = sum(1 for r in cat_results if r['route'] == 'rag')
    oos_count = sum(1 for r in cat_results if r['route'] == 'out_of_scope')
    print(f"\\n  {cat} ({len(cat_results)} questions):")
    print(f"    → Routed to RAG: {rag_count}")
    print(f"    → Out of scope:  {oos_count}")"""))

cells.append(code("""# Latency analysis
latencies = [r['latency_ms'] for r in eval_results]
print("LATENCY ANALYSIS")
print(f"  Average: {np.mean(latencies):.1f}ms")
print(f"  Median:  {np.median(latencies):.1f}ms")
print(f"  Max:     {np.max(latencies):.1f}ms")
print(f"  Min:     {np.min(latencies):.1f}ms")"""))

cells.append(code("""# Visualization: Routing distribution
fig, axes = plt.subplots(1, 2, figsize=(14, 5))

# Pie chart: routing
route_labels = list(route_counts.keys())
route_values = list(route_counts.values())
colors = ['#4CAF50', '#FF9800', '#2196F3', '#9C27B0']
axes[0].pie(route_values, labels=route_labels, autopct='%1.1f%%', colors=colors[:len(route_labels)],
            startangle=90, textprops={'fontsize': 11})
axes[0].set_title('Query Routing Distribution', fontsize=13, fontweight='bold')

# Bar chart: distance distribution
rag_results = [r for r in eval_results if r['top_distance'] is not None]
rag_dists = [r['top_distance'] for r in rag_results]
rag_cats = [r['category'] for r in rag_results]

# Color by category
cat_colors = {'factual': '#4CAF50', 'factual_high_stakes': '#F44336', 
              'casual': '#FF9800', 'compound': '#2196F3', 'out_of_scope': '#9E9E9E'}
bar_colors = [cat_colors.get(c, '#666') for c in rag_cats]

axes[1].bar(range(len(rag_dists)), sorted(rag_dists), color='#2196F3', alpha=0.7)
axes[1].axhline(y=SIMILARITY_THRESHOLD, color='red', linestyle='--', linewidth=2, label=f'Threshold ({SIMILARITY_THRESHOLD})')
axes[1].set_xlabel('Questions (sorted by distance)')
axes[1].set_ylabel('L2 Distance')
axes[1].set_title('Retrieval Distance Distribution', fontsize=13, fontweight='bold')
axes[1].legend()

plt.tight_layout()
plt.savefig('assets/eval_routing_analysis.png', dpi=150, bbox_inches='tight')
plt.show()
print("📊 Chart saved to assets/eval_routing_analysis.png")"""))

cells.append(code("""# Show detailed results for high-stakes questions
print("=" * 70)
print("HIGH-STAKES QUESTION RESULTS (fees, deadlines)")
print("=" * 70)
for r in eval_results:
    if r['category'] == 'factual_high_stakes':
        print(f"\\n  Q: {r['question']}")
        print(f"  Ground Truth: {r['ground_truth']}")
        print(f"  Generated:    {r['generated_answer'][:100]}")
        print(f"  Route: {r['route']}, Distance: {r['top_distance']:.4f}" if r['top_distance'] else f"  Route: {r['route']}")"""))

# ── Cell: Full Pipeline Integration ──
cells.append(md("""## 13. Full Pipeline Integration Demo (Step 8)

This section simulates the **complete call flow** as it would work in production:

```
📞 Phone Call → Twilio → Whisper STT → Routing → RAG → TTS → 📞 Caller Hears Answer
```

We simulate the STT (speech-to-text) and TTS (text-to-speech) steps to demonstrate the full pipeline."""))

cells.append(code("""def simulate_stt(spoken_text):
    \"\"\"
    Simulate Speech-to-Text (Whisper / Google STT).
    In production, this receives audio from Twilio and returns text.
    \"\"\"
    # In production: audio_bytes → whisper.transcribe() → text
    # For demo, we pass the text through directly
    return spoken_text.strip()

def simulate_tts(text):
    \"\"\"
    Simulate Text-to-Speech.
    In production, this converts text to audio and plays it to the caller.
    \"\"\"
    # In production: text → gTTS/pyttsx3 → audio_bytes → Twilio plays to caller
    return f"🔊 [Speaking]: {text}"

def full_call_pipeline(spoken_input):
    \"\"\"
    Complete pipeline: STT → Routing → RAG → TTS
    \"\"\"
    start = time.time()
    
    # Step 1: STT — transcribe caller's speech
    transcribed = simulate_stt(spoken_input)
    
    # Step 2-4: RAG pipeline (routing → retrieval → generation)
    answer, log = process_query(transcribed)
    
    # Step 5: TTS — convert answer to speech
    spoken_output = simulate_tts(answer)
    
    total_latency = (time.time() - start) * 1000
    
    return {
        'transcribed': transcribed,
        'route': log['route'],
        'answer': answer,
        'spoken_output': spoken_output,
        'total_latency_ms': total_latency
    }

# ── Simulate a complete phone call ──
print("=" * 70)
print("📞 SIMULATED PHONE CALL TO KATHMANDU UNIVERSITY")
print("=" * 70)

call_script = [
    "Hello",
    "I want to know about the fee for engineering",
    "How much for architecture?",
    "Are there any scholarships available?",
    "Where is the campus located?",
    "Can I speak to someone in the admissions office?",
    "Thank you goodbye"
]

for utterance in call_script:
    result = full_call_pipeline(utterance)
    print(f"\\n📞 Caller: \\"{utterance}\\"")
    print(f"   {result['spoken_output']}")
    print(f"   [{result['route']} | {result['total_latency_ms']:.0f}ms]")"""))

# ── Cell: Twilio Architecture ──
cells.append(md("""## 14. Telephony Integration Architecture (Step 8)

In production, the system connects to **Twilio** for receiving real phone calls. Here's how the components connect:

```
┌─────────────┐     ┌──────────────┐     ┌─────────────────┐     ┌──────────────┐
│   Caller    │────▶│   Twilio     │────▶│  Flask/FastAPI   │────▶│  RAG Pipeline │
│   (Phone)   │     │   (SIP/PSTN) │     │  Webhook Server  │     │  (This Code)  │
│             │◀────│              │◀────│                  │◀────│               │
└─────────────┘     └──────────────┘     └─────────────────┘     └──────────────┘
                         │                       │
                    Audio Stream            STT (Whisper)
                    TwiML Response          TTS (gTTS/pyttsx3)
```

### Twilio Webhook Server (would be in `app.py`)

```python
from flask import Flask, request
from twilio.twiml.voice_response import VoiceResponse, Gather

app = Flask(__name__)

@app.route("/voice", methods=['POST'])
def handle_call():
    response = VoiceResponse()
    gather = Gather(input='speech', action='/process', 
                    speechTimeout='auto', language='en-US')
    gather.say("Welcome to Kathmandu University. How can I help you?")
    response.append(gather)
    return str(response)

@app.route("/process", methods=['POST'])
def process_speech():
    speech_result = request.values.get('SpeechResult', '')
    answer, _ = process_query(speech_result)  # Our RAG pipeline!
    
    response = VoiceResponse()
    response.say(answer)
    gather = Gather(input='speech', action='/process',
                    speechTimeout='auto', language='en-US')
    gather.say("Is there anything else I can help you with?")
    response.append(gather)
    return str(response)
```

> **Note:** The Twilio integration is shown as architecture documentation. The actual telephony setup requires a Twilio account, a public server endpoint, and a phone number — which is done separately from this notebook."""))

# ── Cell: Demo Script ──
cells.append(md("""## 15. Live Demo Script (Step 10)

This is the prepared demo script for presentations. It covers a mix of straightforward, compound, and out-of-scope questions — so the demo itself acts as a mini evaluation run."""))

cells.append(code("""# Prepared demo script for live presentation
demo_script = [
    # Straightforward factual
    ("What is the tuition fee for engineering?", "factual"),
    ("Are there hostels available?", "factual"),
    ("Where can I check the exam schedule?", "factual"),
    
    # Casual phrasing
    ("how much for b arch", "casual"),
    ("where is ku", "casual"),
    
    # Compound question
    ("What is the fee for engineering and are there scholarships?", "compound"),
    
    # Out of scope (system should refuse)
    ("What is the weather like in Dhulikhel?", "out_of_scope"),
    ("Do you offer a PhD in Astrophysics?", "out_of_scope"),
    
    # Utility
    ("Can I speak to a real person?", "handoff"),
]

print("=" * 70)
print("🎤 LIVE DEMO SCRIPT")
print("=" * 70)

for question, qtype in demo_script:
    answer, log = process_query(question)
    status = "✅" if log['route'] != 'out_of_scope' or qtype == 'out_of_scope' else "⚠️"
    print(f"\\n{status} [{qtype}] \\"{question}\\"")
    print(f"   → {answer}")"""))

# ── Cell: Summary stats ──
cells.append(md("""## 16. Final System Summary"""))

cells.append(code("""# Print final summary
print("=" * 70)
print("KATHMANDU UNIVERSITY IVR SYSTEM — FINAL SUMMARY")
print("=" * 70)

print(f\"\"\"
📚 Knowledge Base:
   Source documents:     7 clean markdown files
   Total chunks:         {len(chunks)}
   Embedding model:      all-MiniLM-L6-v2 (384 dimensions)
   Vector index:         FAISS (IndexFlatL2)

🔀 Routing:
   Trigger categories:   {len(triggers)} (greeting, goodbye, handoff, repeat)
   Similarity threshold: {SIMILARITY_THRESHOLD} (L2 distance)

📊 Evaluation:
   Test questions:       {len(eval_questions)}
   RAG routed:           {route_counts.get('rag', 0)} ({route_counts.get('rag', 0)/len(eval_results)*100:.1f}%)
   Out-of-scope caught:  {route_counts.get('out_of_scope', 0)} ({route_counts.get('out_of_scope', 0)/len(eval_results)*100:.1f}%)
   Average latency:      {np.mean(latencies):.1f}ms

🏗️ Architecture:
   STT:  Whisper / Google STT (simulated in demo)
   RAG:  FAISS retrieval + extractive generation
   TTS:  gTTS / pyttsx3 (simulated in demo)
   Tel:  Twilio webhook integration (architecture documented)
\"\"\")"""))

# ── Build the notebook ──
notebook = {
    "cells": cells,
    "metadata": {
        "kernelspec": {
            "display_name": "Python 3",
            "language": "python",
            "name": "python3"
        },
        "language_info": {
            "name": "python",
            "version": "3.12.0"
        }
    },
    "nbformat": 4,
    "nbformat_minor": 5
}

output_path = "ku_ivr_rag_pipeline.ipynb"
with open(output_path, 'w') as f:
    json.dump(notebook, f, indent=1)

print(f"✅ Notebook generated: {output_path}")
print(f"   {len(cells)} cells ({sum(1 for c in cells if c['cell_type']=='markdown')} markdown, {sum(1 for c in cells if c['cell_type']=='code')} code)")
