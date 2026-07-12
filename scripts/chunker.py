import os
import json
import re
from datetime import datetime

# Basic token approximation (words * 1.3)
def estimate_tokens(text):
    return int(len(text.split()) * 1.3)

def create_chunks(text, max_tokens=300, overlap_tokens=50):
    """
    Split text into chunks, respecting paragraph boundaries where possible.
    """
    paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]
    
    chunks = []
    current_chunk = []
    current_tokens = 0
    
    for p in paragraphs:
        p_tokens = estimate_tokens(p)
        
        if current_tokens + p_tokens > max_tokens and current_chunk:
            # Yield current chunk
            chunks.append("\n\n".join(current_chunk))
            
            # Start new chunk with overlap
            # Find a paragraph that roughly fits the overlap size
            overlap_text = []
            overlap_token_count = 0
            for prev_p in reversed(current_chunk):
                overlap_text.insert(0, prev_p)
                overlap_token_count += estimate_tokens(prev_p)
                if overlap_token_count >= overlap_tokens:
                    break
                    
            current_chunk = overlap_text
            current_chunk.append(p)
            current_tokens = overlap_token_count + p_tokens
        else:
            current_chunk.append(p)
            current_tokens += p_tokens
            
    if current_chunk:
        chunks.append("\n\n".join(current_chunk))
        
    return chunks

def main():
    raw_dir = 'data/rag_corpus/raw'
    output_file = 'data/rag_corpus/chunks/chunks.jsonl'
    
    if not os.path.exists(os.path.dirname(output_file)):
        os.makedirs(os.path.dirname(output_file))
        
    all_chunks = []
    chunk_id_counter = 1
    
    for filename in os.listdir(raw_dir):
        if not filename.endswith('.md'):
            continue
            
        file_path = os.path.join(raw_dir, filename)
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Try to extract the first heading as the title
        title_match = re.search(r'^#\s+(.+)$', content, re.MULTILINE)
        doc_title = title_match.group(1) if title_match else filename
        
        # Split by secondary headings (##) to keep sections somewhat cohesive
        sections = re.split(r'^##\s+', content, flags=re.MULTILINE)
        
        # Process the first part (before any ##)
        if sections[0].strip():
            raw_chunks = create_chunks(sections[0].strip())
            for rc in raw_chunks:
                all_chunks.append({
                    "chunk_id": f"chunk_{chunk_id_counter:04d}",
                    "source_document": filename,
                    "section_title": doc_title,
                    "text": rc,
                    "last_updated": datetime.now().strftime("%Y-%m-%d")
                })
                chunk_id_counter += 1
                
        # Process subsequent sections
        for section in sections[1:]:
            if not section.strip():
                continue
                
            # First line is the section heading
            lines = section.split('\n', 1)
            section_title = lines[0].strip()
            section_content = lines[1].strip() if len(lines) > 1 else ""
            
            if section_content:
                raw_chunks = create_chunks(section_content)
                for rc in raw_chunks:
                    all_chunks.append({
                        "chunk_id": f"chunk_{chunk_id_counter:04d}",
                        "source_document": filename,
                        "section_title": section_title,
                        "text": f"{section_title}\n{rc}",  # Prepend section title for better context
                        "last_updated": datetime.now().strftime("%Y-%m-%d")
                    })
                    chunk_id_counter += 1
                    
    # Write to JSONL
    with open(output_file, 'w', encoding='utf-8') as f:
        for chunk in all_chunks:
            f.write(json.dumps(chunk) + '\n')
            
    print(f"Successfully generated {len(all_chunks)} chunks in {output_file}")

if __name__ == "__main__":
    main()
