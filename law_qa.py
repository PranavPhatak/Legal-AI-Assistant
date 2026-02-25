# ai_engine/law_qa.py

import hashlib
import pickle
import os
from langchain.text_splitter import CharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_huggingface import ChatHuggingFace, HuggingFacePipeline, HuggingFaceEmbeddings
from langchain.chains.question_answering import load_qa_chain
from langchain.text_splitter import RecursiveCharacterTextSplitter

# Global cache for models and embeddings
_embeddings_cache = None
_llm_cache = None

def get_cached_embeddings():
    """Get cached embeddings model"""
    global _embeddings_cache
    if _embeddings_cache is None:
        _embeddings_cache = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2",
            model_kwargs={'device': 'cpu'},  # Force CPU for faster loading
            encode_kwargs={'normalize_embeddings': True}
        )
    return _embeddings_cache

def get_cached_llm():
    """Get cached LLM model"""
    global _llm_cache
    if _llm_cache is None:
        _llm_cache = HuggingFacePipeline.from_model_id(
            model_id='TinyLlama/TinyLlama-1.1B-Chat-v1.0',
            task='text-generation',
            pipeline_kwargs=dict(
                temperature=0.3,  # Lower temperature for faster, more focused responses
                max_new_tokens=500,  # Reduced tokens for faster generation
                do_sample=True,
                pad_token_id=50256
            )
        )
    return _llm_cache

class LawQAEngine:
    def __init__(self, text):
        self.text = text
        self.text_hash = hashlib.md5(text.encode()).hexdigest()
        self.cache_file = f"cache/qa_engine_{self.text_hash}.pkl"
        
        # Create cache directory if it doesn't exist
        os.makedirs("cache", exist_ok=True)
        
        # Try to load from cache first
        if os.path.exists(self.cache_file):
            try:
                with open(self.cache_file, 'rb') as f:
                    cached_data = pickle.load(f)
                    self.texts = cached_data['texts']
                    self.doc_search = cached_data['doc_search']
                    self.embeddings = cached_data['embeddings']
                    self.llm = cached_data['llm']
                    self.chain = cached_data['chain']
                    return
            except:
                # If cache is corrupted, continue with normal initialization
                pass
        
        # Initialize from scratch
        self._initialize_models()
    
    def _initialize_models(self):
        """Initialize models and create cache"""
        # Use smaller chunks for faster processing
        self.text_splitter = CharacterTextSplitter(
            separator="\n",
            chunk_size=600,  # Reduced chunk size
            chunk_overlap=100,  # Reduced overlap
            length_function=len
        )
        self.texts = self.text_splitter.split_text(self.text)
        
        # Use cached embeddings
        self.embeddings = get_cached_embeddings()
        self.doc_search = FAISS.from_texts(self.texts, self.embeddings)
        
        # Use cached LLM
        self.llm = get_cached_llm()
        self.chain = load_qa_chain(self.llm, chain_type="stuff")
        
        # Cache the results
        try:
            with open(self.cache_file, 'wb') as f:
                pickle.dump({
                    'texts': self.texts,
                    'doc_search': self.doc_search,
                    'embeddings': self.embeddings,
                    'llm': self.llm,
                    'chain': self.chain
                }, f)
        except:
            # If caching fails, continue without cache
            pass

    def ask(self, question):
        # Limit search to fewer documents for faster processing
        docs = self.doc_search.similarity_search(question, k=3)  # Only top 3 most relevant docs
        
        # Use a more direct approach for faster generation
        context = "\n".join([doc.page_content for doc in docs])
        prompt = f"Context: {context}\nQuestion: {question}\nAnswer:"
        
        try:
            raw_answer = self.chain.run(input_documents=docs, question=question)
            
            # Clean the answer
            if "Helpful Answer:" in raw_answer:
                answer = raw_answer.split("Helpful Answer:")[-1].strip()
            else:
                answer = raw_answer.strip()
            
            return answer
        except Exception as e:
            return f"Error generating answer: {str(e)}"