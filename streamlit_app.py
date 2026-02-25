import streamlit as st
import requests
from bs4 import BeautifulSoup
import hashlib
import os
import pickle
from ai_engine.law_qa import LawQAEngine

# Configure the page
st.set_page_config(
    page_title="Legal AI Assistant",
    page_icon="⚖️",
    layout="wide"
)

# Initialize session state
if 'qa_engine' not in st.session_state:
    st.session_state.qa_engine = None
if 'current_document' not in st.session_state:
    st.session_state.current_document = None
if 'search_results' not in st.session_state:
    st.session_state.search_results = []
if 'selected_doc_url' not in st.session_state:
    st.session_state.selected_doc_url = None
if 'example_search' not in st.session_state:
    st.session_state.example_search = None

def search_laws(topic):
    """Search for laws on Indian Kanoon"""
    query = topic.replace(" ", "%20")
    url = f"https://indiankanoon.org/search/?formInput={query}+doctypes:laws"
    
    try:
        response = requests.get(url)
        soup = BeautifulSoup(response.content, "html.parser")
        results = soup.find_all("div", class_="result_title")
        
        data = []
        for div in results:
            links = div.find_all("a")
            if len(links) >= 2:
                title = links[0].get_text(strip=True)
                act = links[1].get_text(strip=True)
                link = "https://indiankanoon.org" + links[1]['href']
                data.append({
                    "title": title,
                    "act": act,
                    "link": link
                })
        
        return data[:4]  # Return top 4 results
    except Exception as e:
        st.error(f"Error searching laws: {str(e)}")
        return []

def load_document(doc_url):
    """Load and process a legal document with caching"""
    # Create cache directory
    os.makedirs("cache", exist_ok=True)
    
    # Generate cache key from URL
    url_hash = hashlib.md5(doc_url.encode()).hexdigest()
    cache_file = f"cache/document_{url_hash}.pkl"
    
    # Try to load from cache first
    if os.path.exists(cache_file):
        try:
            with open(cache_file, 'rb') as f:
                cached_data = pickle.load(f)
                law_text = cached_data['law_text']
                st.session_state.qa_engine = LawQAEngine(law_text)
                st.session_state.current_document = doc_url
                return law_text
        except:
            # If cache is corrupted, continue with download
            pass
    
    # Download and process document
    try:
        with st.spinner("Downloading document..."):
            response = requests.get(doc_url, timeout=10)
        
        with st.spinner("Processing document..."):
            soup = BeautifulSoup(response.content, 'html.parser')
            akoma_div = soup.find('div', class_='akoma-ntoso')
            
            if akoma_div:
                law_text = akoma_div.get_text(separator='\n', strip=True)
                
                # Cache the document
                try:
                    with open(cache_file, 'wb') as f:
                        pickle.dump({'law_text': law_text}, f)
                except:
                    pass  # Continue even if caching fails
                
                st.session_state.qa_engine = LawQAEngine(law_text)
                st.session_state.current_document = doc_url
                return law_text
            else:
                st.error("The 'akoma-ntoso' section was not found on this page.")
                return None
    except Exception as e:
        st.error(f"Error loading document: {str(e)}")
        return None

def ask_question(question):
    """Ask a question to the AI about the loaded document"""
    if not st.session_state.qa_engine:
        return "No legal document loaded. Please load a document first."
    
    try:
        # Show progress for AI processing
        with st.spinner("AI is analyzing the document..."):
            answer = st.session_state.qa_engine.ask(question)
        return answer
    except Exception as e:
        return f"Error: {str(e)}"

# Main Streamlit UI
st.title("⚖️ Legal AI Assistant")
st.markdown("Search and analyze Indian legal documents with AI-powered Q&A")

# Create tabs
tab1, tab2 = st.tabs(["📄 Document Analysis", "🔍 Find Similar Cases"])

# Case search functionality
def search_similar_cases(issue_description):
    """Search for similar legal cases based on issue description"""
    # Convert issue to search query
    query = issue_description.replace(" ", "%20")
    url = f"https://indiankanoon.org/search/?formInput={query}"
    
    try:
        response = requests.get(url, timeout=10)
        soup = BeautifulSoup(response.content, "html.parser")
        
        # Find case results
        results = soup.find_all("div", class_="result")
        cases = []
        
        for result in results[:10]:  # Limit to top 10 results
            try:
                # Extract case title
                title_elem = result.find("div", class_="result_title")
                if title_elem:
                    title_link = title_elem.find("a")
                    if title_link:
                        case_title = title_link.get_text(strip=True)
                        case_url = "https://indiankanoon.org" + title_link.get('href', '')
                        
                        # Extract case details
                        case_details = result.find("div", class_="result_snippet")
                        case_snippet = case_details.get_text(strip=True) if case_details else "No details available"
                        
                        # Extract court and date if available
                        court_info = result.find("div", class_="result_source")
                        court = court_info.get_text(strip=True) if court_info else "Court information not available"
                        
                        cases.append({
                            "title": case_title,
                            "url": case_url,
                            "snippet": case_snippet,
                            "court": court
                        })
            except Exception as e:
                continue
        
        return cases
    except Exception as e:
        st.error(f"Error searching cases: {str(e)}")
        return []

# Tab 1: Document Analysis
with tab1:
    # Sidebar for search
    with st.sidebar:
        st.header("🔍 Search Legal Documents")
    
    # Search form
    with st.form("search_form"):
        topic = st.text_input("Enter legal topic to search:", placeholder="e.g., contract law, criminal procedure")
        search_button = st.form_submit_button("Search", use_container_width=True)
    
    if search_button and topic:
        with st.spinner("Searching for legal documents..."):
            results = search_laws(topic)
            st.session_state.search_results = results
            
            if results:
                st.success(f"Found {len(results)} results")
                
                for i, result in enumerate(results):
                    with st.expander(f"{i+1}. {result['title']}"):
                        st.write(f"**Act:** {result['act']}")
                        st.write(f"**Link:** {result['link']}")
                        
                        if st.button(f"Load Document {i+1}", key=f"load_{i}"):
                            st.session_state.selected_doc_url = result['link']
                            st.rerun()
            else:
                st.warning("No results found. Try a different search term.")
    
    # Handle document loading
    if st.session_state.selected_doc_url:
        # Check if document is already cached
        url_hash = hashlib.md5(st.session_state.selected_doc_url.encode()).hexdigest()
        cache_file = f"cache/document_{url_hash}.pkl"
        
        if os.path.exists(cache_file):
            st.info("📁 Loading from cache...")
        else:
            st.info("🌐 Downloading document...")
        
        law_text = load_document(st.session_state.selected_doc_url)
        if law_text:
            st.success("✅ Document loaded successfully!")
            st.session_state.selected_doc_url = None  # Reset
        else:
            st.error("❌ Failed to load document")
            st.session_state.selected_doc_url = None
    
    # Display search results persistently
    if st.session_state.search_results:
        st.markdown("---")
        st.subheader("📋 Search Results")
        for i, result in enumerate(st.session_state.search_results):
            with st.expander(f"{i+1}. {result['title']}"):
                st.write(f"**Act:** {result['act']}")
                st.write(f"**Link:** {result['link']}")
                
                if st.button(f"Load Document {i+1}", key=f"load_persistent_{i}"):
                    st.session_state.selected_doc_url = result['link']
                    st.rerun()

# Main content area
col1, col2 = st.columns([1, 1])

with col1:
    st.header("📄 Document Status")
    
    if st.session_state.current_document:
        st.success("✅ Document loaded and ready for Q&A")
        st.write(f"**Current document:** {st.session_state.current_document}")
        
        # Show cache status
        url_hash = hashlib.md5(st.session_state.current_document.encode()).hexdigest()
        cache_file = f"cache/document_{url_hash}.pkl"
        if os.path.exists(cache_file):
            st.info("📁 Document cached for faster future loading")
        
        col1a, col1b = st.columns(2)
        with col1a:
            if st.button("Clear Document", type="secondary"):
                st.session_state.qa_engine = None
                st.session_state.current_document = None
                st.rerun()
        with col1b:
            if st.button("Clear All Cache", type="secondary"):
                import shutil
                if os.path.exists("cache"):
                    shutil.rmtree("cache")
                st.success("Cache cleared!")
                st.rerun()
    else:
        st.info("No document loaded. Use the search in the sidebar to find and load a legal document.")
        
        # Show cache info
        if os.path.exists("cache"):
            cache_files = [f for f in os.listdir("cache") if f.endswith('.pkl')]
            if cache_files:
                st.info(f"📁 {len(cache_files)} documents cached for faster loading")

with col2:
    st.header("🤖 AI Q&A")
    
    if st.session_state.qa_engine:
        # Question input
        question = st.text_area(
            "Ask a question about the loaded document:",
            placeholder="e.g., What are the key provisions? What does this law say about...?",
            height=100
        )
        
        col2a, col2b = st.columns([3, 1])
        with col2a:
            if st.button("Ask AI", type="primary", use_container_width=True):
                if question.strip():
                    # Create a progress bar
                    progress_bar = st.progress(0)
                    status_text = st.empty()
                    
                    status_text.text("🔍 Searching document...")
                    progress_bar.progress(25)
                    
                    status_text.text("🧠 AI is analyzing...")
                    progress_bar.progress(50)
                    
                    answer = ask_question(question)
                    progress_bar.progress(75)
                    
                    status_text.text("✨ Generating response...")
                    progress_bar.progress(100)
                    
                    st.session_state.last_answer = answer
                    status_text.text("✅ Complete!")
                else:
                    st.warning("Please enter a question.")
        
        with col2b:
            if st.button("Clear Q&A", type="secondary"):
                if 'last_answer' in st.session_state:
                    del st.session_state.last_answer
                st.rerun()
        
        # Display answer
        if 'last_answer' in st.session_state:
            st.markdown("### 💡 Answer:")
            st.write(st.session_state.last_answer)
            
            # Add a copy button
            if st.button("📋 Copy Answer"):
                st.write("Answer copied to clipboard!")
    else:
        st.info("Load a document first to start asking questions.")

    # Footer
    st.markdown("---")
    st.markdown("**Legal AI Assistant** - Powered by Streamlit and LangChain")

# Tab 2: Find Similar Cases
with tab2:
    st.header("🔍 Find Similar Legal Cases")
    st.markdown("Describe your legal issue and find similar cases from Indian courts")
    
    # Case search form
    with st.form("case_search_form"):
        issue_description = st.text_area(
            "Describe your legal issue:",
            placeholder="e.g., My wife beats me, I was cheated in a property deal, My employer is not paying salary...",
            height=100,
            help="Be specific about your situation. The more details you provide, the better the search results."
        )
        
        search_cases_button = st.form_submit_button("🔍 Find Similar Cases", type="primary", use_container_width=True)
    
    if search_cases_button and issue_description.strip():
        with st.spinner("Searching for similar cases..."):
            cases = search_similar_cases(issue_description)
            
            if cases:
                st.success(f"Found {len(cases)} similar cases")
                
                # Display cases
                for i, case in enumerate(cases, 1):
                    with st.expander(f"Case {i}: {case['title'][:80]}..."):
                        st.markdown(f"**Title:** {case['title']}")
                        st.markdown(f"**Court:** {case['court']}")
                        st.markdown(f"**Details:** {case['snippet']}")
                        
                        col_a, col_b = st.columns([3, 1])
                        with col_a:
                            st.markdown(f"**Link:** {case['url']}")
                        with col_b:
                            if st.button(f"View Case {i}", key=f"view_case_{i}"):
                                st.markdown(f"[Open Case {i}]({case['url']})")
                
                # Summary of findings
                st.markdown("---")
                st.subheader("📊 Summary")
                st.info(f"Found {len(cases)} cases related to your issue. Review the cases above to understand how similar situations were handled in Indian courts.")
                
            else:
                st.warning("No similar cases found. Try rephrasing your issue or using different keywords.")
    
    elif search_cases_button and not issue_description.strip():
        st.warning("Please describe your legal issue.")
    
    # Example searches
    st.markdown("---")
    st.subheader("💡 Example Searches")
    
    example_searches = [
        "My wife beats me and threatens me",
        "I was cheated in a property deal",
        "My employer is not paying my salary",
        "I was injured in a car accident",
        "My landlord is asking me to vacate without notice",
        "I was arrested without proper reason"
    ]
    
    cols = st.columns(2)
    for i, example in enumerate(example_searches):
        with cols[i % 2]:
            if st.button(f"🔍 {example}", key=f"example_{i}"):
                st.session_state.example_search = example
                st.rerun()
    
    # Handle example search
    if 'example_search' in st.session_state:
        st.text_area("Your issue:", value=st.session_state.example_search, key="example_issue")
        if st.button("Search with this example"):
            with st.spinner("Searching for similar cases..."):
                cases = search_similar_cases(st.session_state.example_search)
                # Display results (same as above)
                if cases:
                    st.success(f"Found {len(cases)} similar cases")
                    for i, case in enumerate(cases, 1):
                        with st.expander(f"Case {i}: {case['title'][:80]}..."):
                            st.markdown(f"**Title:** {case['title']}")
                            st.markdown(f"**Court:** {case['court']}")
                            st.markdown(f"**Details:** {case['snippet']}")
                            st.markdown(f"**Link:** {case['url']}")
            del st.session_state.example_search

# Footer
st.markdown("---")
st.markdown("**Legal AI Assistant** - Powered by Streamlit and LangChain")
