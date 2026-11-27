# 🧠 InfoWeave AI – Personal Information Intelligence Platform

**Transform documents into searchable knowledge with AI.**

InfoWeave AI is an AI-powered personal information intelligence platform that processes documents, extracts useful information, enables semantic search, and provides contextual answers using Retrieval-Augmented Generation (RAG).

The platform combines Natural Language Processing, vector databases, and locally running Large Language Models to make information easier to retrieve and understand.

## 🎯 Problem Statement

Important information is often scattered across PDF files, Word documents, and text files. Finding specific information across multiple documents can be time-consuming.

InfoWeave AI addresses this problem by providing document processing, intelligent information extraction, semantic search, and AI-powered question answering in one platform.

## ✨ Implemented Features

- **Document Upload:** Supports PDF, DOCX, and TXT files.
- **Text Extraction:** Extracts text using PyMuPDF and python-docx.
- **Text Chunking:** Splits documents into smaller overlapping chunks.
- **Semantic Embeddings:** Converts text into numerical embeddings using Sentence Transformers.
- **Vector Storage:** Stores document embeddings in Qdrant.
- **Semantic Search:** Retrieves relevant document passages based on meaning.
- **Document Management:** Maintains document metadata using PostgreSQL and SQLAlchemy.
- **Duplicate Detection:** Identifies duplicate document content.
- **NLP Processing:** Uses spaCy for text processing and information extraction.
- **Named Entity Recognition:** Uses Hugging Face BERT-NER to identify named entities.
- **RAG-Based Question Answering:** Retrieves relevant document context to generate answers.
- **Local LLM Integration:** Uses Ollama with Qwen 2.5 (1.5B) for locally generated responses.
- **Source Retrieval:** Provides references to retrieved document passages.

## 🛠️ Technology Stack

| Category | Technologies |
|---|---|
| Frontend | HTML5, CSS3, JavaScript |
| Backend | Python, FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Vector Database | Qdrant |
| NLP | spaCy |
| Named Entity Recognition | Hugging Face BERT-NER |
| Embeddings | Sentence Transformers |
| Language Model | Qwen 2.5 (1.5B) |
| LLM Runtime | Ollama |
| AI Architecture | Retrieval-Augmented Generation (RAG) |
| Document Processing | PyMuPDF, python-docx |

## 🏗️ System Architecture

```text
              INFOWeave AI
                   |
                Frontend
           HTML / CSS / JavaScript
                   |
              FastAPI Backend
                   |
        +----------+----------+
        |                     |
 Document Processing     NLP Processing
        |                     |
   Text Extraction      spaCy / BERT-NER
        |                     |
   Text Chunking       Information Extraction
        |                     |
   Embedding Generation      |
        |                     |
     Qdrant              PostgreSQL
        |               SQLAlchemy
        +----------+----------+
                   |
             RAG Pipeline
                   |
          Semantic Retrieval
                   |
             Ollama + Qwen
                   |
          AI-Generated Answers
          with Source References
```

## 🔄 How It Works

1. Users upload PDF, DOCX, or TXT documents.
2. FastAPI processes the uploaded files.
3. PyMuPDF, python-docx, or Python file handling extracts the text.
4. Extracted content is cleaned and divided into overlapping chunks.
5. Sentence Transformers generates 384-dimensional embeddings.
6. Qdrant stores the embeddings for semantic retrieval.
7. PostgreSQL stores structured document metadata.
8. Users submit questions through the AI interface.
9. The system converts questions into embeddings and retrieves relevant passages from Qdrant.
10. Retrieved context is passed to the Qwen language model through Ollama.
11. The model generates contextual answers with source references.

## 🧠 RAG Implementation

InfoWeave AI uses Retrieval-Augmented Generation to provide answers grounded in uploaded documents.

**Embedding Model:** `sentence-transformers/all-MiniLM-L6-v2`

- Embedding dimensions: 384
- Chunk size: 1,000 characters
- Chunk overlap: 150 characters
- Similarity metric: Cosine similarity

**Language Model:** `qwen2.5:1.5b`

Ollama runs the language model locally, eliminating the need for a paid cloud LLM API for generation.

## 📁 Project Structure

```text
InfoWeave-AI/
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── core/
│   │   │   └── config.py
│   │   ├── api/
│   │   │   ├── documents.py
│   │   │   ├── knowledge.py
│   │   │   └── rag.py
│   │   ├── database/
│   │   ├── models/
│   │   │   └── document.py
│   │   └── services/
│   │       ├── document_registry.py
│   │       └── vector_store.py
│   │
│   ├── data/
│   ├── tests/
│   ├── .env
│   └── requirements.txt
│
├── frontend/
│   ├── index.html
│   ├── css/
│   │   └── style.css
│   └── js/
│       ├── main.js
│       ├── api.js
│       └── dashboard.js
│
└── README.md
```

## ⚙️ Installation & Setup

### Prerequisites

- Python 3.10+
- PostgreSQL
- Ollama
- Git

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/infoweave-ai.git
cd infoweave-ai
```

### 2. Set up the Python environment

```bash
cd backend

python -m venv venv

venv\Scripts\activate

pip install -r requirements.txt
```

### 3. Configure environment variables

Configure the PostgreSQL connection and application settings in the `.env` file according to the backend configuration.

### 4. Download the language model

```bash
ollama pull qwen2.5:1.5b
```

Ensure Ollama is running.

### 5. Start the backend

```bash
uvicorn app.main:app --reload
```

Backend:

`http://127.0.0.1:8000`

API documentation:

`http://127.0.0.1:8000/docs`

### 6. Launch the frontend

Open `frontend/index.html` using a local development server such as VS Code Live Server.

## 🔌 API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/v1/knowledge/index` | Index document content |
| POST | `/api/v1/knowledge/search` | Semantic document search |
| GET | `/api/v1/knowledge/status` | Vector database status |
| POST | `/api/v1/rag/ask` | RAG-based question answering |
| GET | `/api/v1/documents` | List documents |
| GET | `/api/v1/documents/search` | Search document filenames |
| GET | `/api/v1/documents/{document_id}` | Retrieve document details |
| DELETE | `/api/v1/documents/{document_id}` | Delete a document |

## ⚡ Technical Highlights

- Hybrid database architecture using PostgreSQL and Qdrant.
- Semantic retrieval using Sentence Transformers.
- Locally hosted LLM integration through Ollama.
- Duplicate-content detection.
- Deterministic UUID5 vector identification.
- Persistent vector storage.
- Scoped vector deletion for document management.
- Modular FastAPI backend architecture.
- Source-based contextual AI responses.

## ⚠️ Limitations

- Supports PDF, DOCX, and TXT document formats.
- Scanned PDFs without extractable text are not currently supported through OCR.
- Designed as a locally running application prototype.

## 👩‍💻 Author

**V S Vedha Vikhashinee**

GitHub: [Vedha-sn4](https://github.com/Vedha-sn4)

---

*InfoWeave AI – Making personal information easier to organize, search, and understand.*
