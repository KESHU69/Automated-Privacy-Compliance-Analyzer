import json
import pdfplumber
import os
import chromadb
from sentence_transformers import SentenceTransformer
import google.generativeai as genai
import time

# 1. AI API Configuration

GEMINI_API_KEY = "API_KEY" 
genai.configure(api_key=GEMINI_API_KEY)

# Using Gemini 2.5 Flash for high-speed, high-quota text reasoning
llm_judge = genai.GenerativeModel('gemini-2.5-flash')

# Initialize Embedding Model and Vector DB
print("Loading AI Embedding Model...")
embedding_model = SentenceTransformer('all-MiniLM-L6-v2') 
chroma_client = chromadb.Client() 

# 2. Helper Functions
def load_rules(filepath="rulebook.json"):
    """Loads the compliance rulebook from a JSON file."""
    try:
        with open(filepath, 'r') as file:
            return json.load(file)
    except FileNotFoundError:
        print(f"Error: {filepath} not found.")
        return None

def extract_text_from_pdf(pdf_path):
    """Extracts raw text from a given PDF document."""
    if not os.path.exists(pdf_path):
        print(f"Error: PDF file {pdf_path} not found.")
        return ""

    extracted_text = ""
    try:
        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    extracted_text += page_text + "\n"
        return extracted_text
    except Exception as e:
        print(f"Error reading PDF: {e}")
        return ""

def chunk_text(text, chunk_size=150, overlap=30):
    """Breaks a large document into smaller overlapping chunks."""
    words = text.split()
    chunks = [" ".join(words[i:i + chunk_size]) for i in range(0, len(words), chunk_size - overlap)]
    return [c for c in chunks if c]


# 3. The Advanced RAG + LLM Engine
def analyze_policy(pdf_path):
    """The main RAG pipeline: Extracts, embeds, retrieves, and uses LLM to judge."""
    print(f"\n--- Starting Advanced AI Audit for {pdf_path} ---")
    
    # Step A: Load rules and extract text
    rules_data = load_rules()
    raw_text = extract_text_from_pdf(pdf_path)
    if not rules_data or not raw_text:
        return {"error": "Failed to load rules or document."}

    # Step B: Chunking
    chunks = chunk_text(raw_text)
    print(f"Document split into {len(chunks)} searchable chunks.")

    # Step C: Setup Vector Database
    collection_name = "policy_doc"
    try:
        chroma_client.delete_collection(name=collection_name)
    except Exception:
        pass
    collection = chroma_client.create_collection(name=collection_name)

    # Step D: Embed and Store
    print("Generating Vector Embeddings...")
    embeddings = embedding_model.encode(chunks).tolist()
    collection.add(
        embeddings=embeddings,
        documents=chunks,
        ids=[f"chunk_{i}" for i in range(len(chunks))]
    )

    # Step E: Consult LLM Judge
    print("Consulting LLM Judge for Compliance...")
    audit_results = {"GDPR": [], "NIST_CSF": []}

    for framework, rule_list in rules_data['frameworks'].items():
        for rule in rule_list:
            # 1. Retrieve the best context using Vector Search
            query_text = rule['description'] + " " + " ".join(rule['target_keywords'])
            query_embedding = embedding_model.encode(query_text).tolist()

            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=3  # Grab top 3 chunks for maximum context
            )
            
            context_text = " ".join(results['documents'][0]) if results['documents'] else "No text found."

            # 2. Prompt the LLM
            prompt = f"""
            You are an expert Cybersecurity and Privacy Compliance Auditor.
            Evaluate if the following document excerpt satisfies the given compliance rule.

            RULE TO CHECK: {rule['description']}
            
            DOCUMENT EXCERPT: 
            "{context_text}"

            Analyze the text. Does it explicitly satisfy the rule?
            You must respond EXACTLY in this format:
            STATUS: [PASS or FAIL]
            REASON: [Provide a 1-2 sentence explanation of your decision based on the text]
            """

            passed = False
            reason = "Failed to analyze."

            # 3. INTELLIGENT RETRY LOOP: Handles the 5-requests-per-minute free tier limit safely
            for attempt in range(3):
                try:
                    response = llm_judge.generate_content(prompt)
                    verdict_text = response.text
                    print(f"\n[{rule['category']}] LLM Verdict:\n{verdict_text.strip()}")
                    
                    passed = "STATUS: PASS" in verdict_text.upper()
                    
                    # Extract the reasoning text cleanly
                    reason_split = verdict_text.split("REASON:")
                    reason = reason_split[1].strip() if len(reason_split) > 1 else verdict_text.strip()
                    break # Success! Break out of the retry loop

                except Exception as e:
                    if "429" in str(e) or "Quota" in str(e):
                        print(f"[{rule['category']}] API Limit Hit. AI resting for 35 seconds to clear quota...")
                        time.sleep(35) # Wait for the minute timer to reset
                    else:
                        print(f"LLM API Error: {e}")
                        reason = "API connection error."
                        break

            # 4. Append to final report
            audit_results[framework].append({
                "rule_id": rule['id'],
                "category": rule['category'],
                "status": "PASS" if passed else "FAIL",
                "reason": reason
            })
            
            # 5. Polite API Throttling
            print("Pausing for 4 seconds to respect API limits...")
            time.sleep(4) 

    print("\nAdvanced Audit Complete!")
    return audit_results

# Optional Testing Block
if __name__ == "__main__":
    print("Analyzer loaded successfully. Run via uvicorn app:app to start the server.")