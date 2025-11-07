from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from pypdf import PdfReader
import os
from dotenv import load_dotenv
import shutil
from openai import OpenAI

load_dotenv(dotenv_path="../.env")

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize OpenAI client (works with OpenRouter too)
client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY"),
    base_url="https://openrouter.ai/api/v1"
)

# Store document chunks in memory
document_chunks = []

class ChatRequest(BaseModel):
    query: str

def split_text(text, chunk_size=1000, overlap=200):
    """Simple text splitter"""
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start = end - overlap
    return chunks

def simple_search(query, chunks, top_k=3):
    """Improved search - returns most relevant chunks or all if query is broad"""
    query_lower = query.lower()
    
    # For very broad queries, return more chunks
    broad_terms = ["what", "tell", "explain", "describe", "summary", "summarize", "about", "content", "pdf", "document"]
    if len(query.split()) <= 5 and any(term in query_lower for term in broad_terms):
        # Return first chunks which usually contain intro/overview
        return [chunk["text"] for chunk in chunks[:min(top_k * 2, len(chunks))]]
    
    query_words = set(query_lower.split())
    # Remove common words
    stop_words = {"what", "is", "the", "a", "an", "in", "on", "at", "to", "for", "of", "and", "or"}
    query_words = query_words - stop_words
    
    scores = []
    
    for chunk in chunks:
        chunk_text = chunk["text"]
        chunk_lower = chunk_text.lower()
        score = 0
        
        # 1. Exact phrase match
        if query_lower in chunk_lower:
            score += 1000
        
        # 2. Check each query word
        for qword in query_words:
            if len(qword) > 2:
                # Exact word match
                if qword in chunk_lower.split():
                    score += 50
                # Partial match
                elif qword in chunk_lower:
                    score += 20
        
        # 3. Word overlap
        chunk_words = set(chunk_lower.split()) - stop_words
        overlap = len(query_words & chunk_words)
        score += overlap * 30
        
        scores.append((score, chunk_text))
    
    # Sort by score
    scores.sort(reverse=True, key=lambda x: x[0])
    
    # If no matches found, return first chunks
    if scores[0][0] == 0:
        return [chunk["text"] for chunk in chunks[:top_k]]
    
    return [text for _, text in scores[:top_k]]

@app.post("/upload")
async def upload_pdf(file: UploadFile = File(...)):
    global document_chunks
    
    try:
        print(f"Received file: {file.filename}")
        
        if not file.filename.endswith('.pdf'):
            raise HTTPException(status_code=400, detail="Only PDF files are allowed")
        
        # Save uploaded file temporarily
        temp_path = f"temp_{file.filename}"
        with open(temp_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        print(f"File saved to: {temp_path}")
        
        # Extract text from PDF
        print("Extracting text from PDF...")
        reader = PdfReader(temp_path)
        text = ""
        for page in reader.pages:
            text += page.extract_text()
        
        print(f"Extracted {len(text)} characters")
        
        # Split text into chunks
        print("Splitting text into chunks...")
        chunks = split_text(text)
        print(f"Created {len(chunks)} chunks")
        
        # Store chunks (no embeddings needed for simple search)
        print("Storing chunks...")
        document_chunks = []
        for i, chunk in enumerate(chunks):
            document_chunks.append({
                "text": chunk
            })
        
        print("Upload complete!")
        return {"message": f"PDF uploaded successfully. {len(chunks)} chunks created."}
    
    except Exception as e:
        print(f"ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
    
    finally:
        # Clean up temp file
        if os.path.exists(temp_path):
            os.remove(temp_path)
            print(f"Cleaned up temp file: {temp_path}")

@app.post("/chat")
async def chat(request: ChatRequest):
    global document_chunks
    
    query_lower = request.query.lower().strip()
    
    # Allow chatting without PDF - just general conversation
    if not document_chunks:
        response = client.chat.completions.create(
            model="openai/gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "You are a helpful AI assistant. Have natural conversations with users. You can also help them analyze PDF documents if they upload one."},
                {"role": "user", "content": request.query}
            ],
            temperature=0.7
        )
        return {"answer": response.choices[0].message.content}
    
    # List of non-document queries
    general_queries = [
        "hi", "hello", "hey", "thanks", "thank you", "bye", "goodbye",
        "yes", "no", "ok", "okay", "sure", "yep", "nope",
        "weather", "time", "date", "news", "how are you"
    ]
    
    # Check if it's a general/casual message (not about the document)
    is_general = (
        len(request.query.split()) <= 3 and 
        any(word in query_lower for word in general_queries)
    ) or any(query_lower.startswith(word) for word in ["what is the", "what's the", "tell me about the"] 
             if word + " weather" in query_lower or word + " time" in query_lower)
    
    # Handle general conversation without document context
    if is_general:
        response = client.chat.completions.create(
            model="openai/gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "You are a helpful AI assistant. Respond naturally and conversationally. You help users chat with their PDF documents. For greetings, be friendly. For questions outside your scope (like weather, time), politely explain you can help with their document instead."},
                {"role": "user", "content": request.query}
            ],
            temperature=0.7
        )
        return {"answer": response.choices[0].message.content}
    
    # Document-related query - find relevant chunks
    # For broad questions, use more chunks
    broad_questions = ["what is", "what's in", "summarize", "summary", "about", "tell me", "explain"]
    is_broad = any(phrase in query_lower for phrase in broad_questions)
    
    if is_broad:
        # Use more chunks for broad questions
        relevant_chunks = simple_search(request.query, document_chunks, top_k=5)
    else:
        # Use fewer chunks for specific questions
        relevant_chunks = simple_search(request.query, document_chunks, top_k=3)
    
    context = "\n\n".join(relevant_chunks)
    
    # Generate answer using document context
    response = client.chat.completions.create(
        model="openai/gpt-3.5-turbo",
        messages=[
            {"role": "system", "content": "You are a helpful AI assistant. Answer questions based on the document excerpts provided. Provide detailed, informative answers using the content given. If asked broad questions like 'what is in the PDF', summarize the main topics and key information from the excerpts."},
            {"role": "user", "content": f"Here are excerpts from a document:\n\n{context}\n\nUser question: {request.query}\n\nProvide a comprehensive answer:"}
        ],
        temperature=0.5
    )
    
    answer = response.choices[0].message.content
    
    return {"answer": answer}

@app.get("/")
async def root():
    return {"message": "ChatGPT MVP Backend is running"}
