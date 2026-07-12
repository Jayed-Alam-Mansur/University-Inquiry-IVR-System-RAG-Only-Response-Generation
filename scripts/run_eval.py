import json
import os
import sys

# Ensure the parent directory is in the path so we can import rag_pipeline
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scripts.rag_pipeline import RAGPipeline

def run_evaluation():
    eval_file = 'data/eval/eval_questions.json'
    results_file = 'data/eval/eval_results.json'
    
    if not os.path.exists(eval_file):
        print(f"Evaluation file not found: {eval_file}")
        return
        
    with open(eval_file, 'r', encoding='utf-8') as f:
        questions = json.load(f)
        
    print(f"Starting evaluation of {len(questions)} questions...")
    
    try:
        pipeline = RAGPipeline()
    except Exception as e:
        print(f"Failed to initialize pipeline: {e}")
        return
        
    results = []
    stats = {
        'total': len(questions),
        'routes': {},
        'categories': {}
    }
    
    for i, item in enumerate(questions):
        print(f"Processing [{i+1}/{len(questions)}]: {item['question']}")
        
        # Track category stats
        cat = item['category']
        stats['categories'][cat] = stats['categories'].get(cat, 0) + 1
        
        # Run pipeline
        res = pipeline.process_query(item['question'])
        
        # Track routing stats
        route = res['route']
        stats['routes'][route] = stats['routes'].get(route, 0) + 1
        
        # Store result
        result_item = {
            'question': item['question'],
            'ground_truth': item['ground_truth'],
            'category': cat,
            'pipeline_route': route,
            'top_chunk_distance': res['retrieved'][0]['distance'] if res['retrieved'] else None,
            'retrieved_chunks': [r['chunk_id'] for r in res['retrieved']],
            'generated_answer': res['answer']
        }
        results.append(result_item)
        
    # Write results
    with open(results_file, 'w', encoding='utf-8') as f:
        json.dump({
            'stats': stats,
            'results': results
        }, f, indent=2)
        
    print(f"\nEvaluation complete. Results saved to {results_file}")
    print("\n--- Routing Summary ---")
    for route, count in stats['routes'].items():
        print(f"  {route}: {count} ({count/stats['total']*100:.1f}%)")

if __name__ == "__main__":
    run_evaluation()
