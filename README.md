# Legal AI Assistant - Streamlit App

A Streamlit-based legal document search and AI-powered Q&A application for Indian legal documents.

## Features

- 🔍 Search Indian legal documents from Indian Kanoon
- 📄 Load and analyze legal documents
- 🤖 AI-powered Q&A using LangChain and HuggingFace models
- 💬 Interactive chat interface
- 🔍 Find similar legal cases based on your issue description
- 📊 Case similarity search with real Indian court cases

## Installation

1. Install the required dependencies:
```bash
pip install -r requirements.txt
```

## Usage

Run the Streamlit app:
```bash
streamlit run streamlit_app.py
```

The app will open in your browser at `http://localhost:8501`

## How to Use

### Tab 1: Document Analysis
1. **Search for Documents**: Use the sidebar to search for legal topics
2. **Load a Document**: Click "Load Document" on any search result
3. **Ask Questions**: Once a document is loaded, ask questions about it in the Q&A section

### Tab 2: Find Similar Cases
1. **Describe Your Issue**: Type your legal problem in the text area
2. **Search for Cases**: Click "Find Similar Cases" to search Indian Kanoon
3. **Review Results**: Browse through similar cases with details and court information
4. **Use Examples**: Try the example searches for common legal issues

## Dependencies

- Streamlit for the web interface
- LangChain for AI processing
- HuggingFace models for embeddings and text generation
- BeautifulSoup for web scraping
- FAISS for vector storage
