# ChatGPT MVP - Chat with Your PDFs

A minimal ChatGPT-like application that lets you upload PDFs and chat with them using OpenAI's GPT models.

## Features

- 📄 Upload and process PDF documents
- 🤖 Chat with your documents using GPT-3.5-turbo
- 🔍 FAISS vector store for efficient similarity search
- ⚡ FastAPI backend with LangChain
- 💻 Streamlit frontend

## Setup

### 1. Configure OpenAI API Key

Edit `.env` file and add your OpenAI API key:
```
OPENAI_API_KEY=sk-your-actual-api-key-here
```

### 2. Install Dependencies

```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

Note: Streamlit is included in the backend requirements, so you only need to install once.

### 3. Run the Application

#### Option A: Use the batch script (Recommended)
```bash
run_chatgpt_mvp.bat
```

This will automatically:
- Start the backend server on http://localhost:8000
- Start the Streamlit frontend on http://localhost:8501
- Open both in separate terminal windows

#### Option B: Manual start

Terminal 1 (Backend):
```bash
cd backend
venv\Scripts\activate
uvicorn app:app --reload
```

Terminal 2 (Frontend):
```bash
cd frontend
..\backend\venv\Scripts\activate
streamlit run app.py
```

## Usage

1. Open http://localhost:8501 in your browser
2. Upload a PDF file using the sidebar
3. Click "Upload & Process" to process the document
4. Start asking questions about your PDF in the chat interface
5. The AI will answer based on the content of your document

## API Endpoints

- `POST /upload` - Upload and process a PDF file
- `POST /chat` - Send a query and get an AI response
- `GET /` - Health check

## Tech Stack

- **Backend**: FastAPI, LangChain, OpenAI API
- **Frontend**: Streamlit
- **Vector Store**: FAISS
- **PDF Processing**: pypdf
- **LLM**: GPT-3.5-turbo
- **Embeddings**: OpenAI text-embedding-ada-002
