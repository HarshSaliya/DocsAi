import streamlit as st
import os
import base64
import pandas as pd

from app.core.logger import get_logger
from app.core.config import COLLECTION_NAME
from app.parsers.router import FileRouter
from app.services.retrieval import RagPipeline
from app.store.qdrant_store import VectorStore

logger = get_logger(__name__)

# Configure the Streamlit page layout
st.set_page_config(page_title="Personal AI Assistant", page_icon="🤖", layout="wide")

# Custom CSS to fix padding, margins, and harmonize sizes
st.markdown("""
<style>
    /* Reduce top padding from default Streamlit empty space */
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 1.5rem;
        max-width: 98%;
    }
    /* Add subtle borders and round corners to the PDF iframe */
    iframe {
        border-radius: 10px;
        border: 1px solid #ddd;
    }
    /* Standardize the file uploader padding */
    .stFileUploader {
        padding-bottom: 1rem;
    }
    /* Harmonize headers */
    h1, h2, h3 {
        padding-bottom: 0.5rem;
    }
</style>
""", unsafe_allow_html=True)


# Ensure upload directory exists for storing files temporarily
UPLOAD_DIR = "media/ui_uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Initialize Session State
if "vector_store" not in st.session_state:
    st.session_state.vector_store = VectorStore()
    
if "pipeline" not in st.session_state:
    st.session_state.pipeline = RagPipeline(vector_store=st.session_state.vector_store)

if "messages" not in st.session_state:
    st.session_state.messages = []

if "uploaded_file_path" not in st.session_state:
    st.session_state.uploaded_file_path = None

if "file_type" not in st.session_state:
    st.session_state.file_type = None

st.title("🤖 Intelligent Document Analyst")
st.markdown("---")

# Split Screen layout: 1:1 ratio
left_col, right_col = st.columns([1, 1], gap="large")

with left_col:
    st.subheader("📄 Document Viewer")
    uploaded_file = st.file_uploader(
        "Drag and drop a PDF, CSV, or Excel file here", 
        type=["pdf", "csv", "xlsx", "xls"],
        label_visibility="collapsed"
    )

    if uploaded_file is not None:
        file_path = os.path.join(UPLOAD_DIR, uploaded_file.name)
        file_ext = os.path.splitext(file_path)[1].lower()
        
        if file_ext == ".pdf":
            file_category = "pdf"
        elif file_ext in [".csv", ".xlsx", ".xls"]:
            file_category = "spreadsheet"
        else:
            file_category = "unknown"
            
        if st.session_state.uploaded_file_path != file_path:
            with open(file_path, "wb") as f:
                f.write(uploaded_file.getbuffer())
                
            st.session_state.uploaded_file_path = file_path
            st.session_state.file_type = file_category
            st.session_state.messages = []

            with st.status(f"Ingesting '{uploaded_file.name}' into Memory...", expanded=True) as status:
                st.write("Extracting Text & Data...")
                try:
                    router = FileRouter(file_path=file_path)
                    parser = router.get_parser()
                    
                    st.write("Chunking File Content...")
                    chunks = parser.to_chunks()
                    
                    st.write("Creating Embeddings & Saving securely to Qdrant Database...")
                    st.session_state.vector_store.save_in_vector_store(
                        chunks=chunks,
                        file_type=parser.file_type,
                        source_file=parser.file_path,
                    )
                    status.update(label=f"Ingestion Complete! {len(chunks)} Chunks Embedded.", state="complete", expanded=False)
                except Exception as e:
                    status.update(label="Ingestion Failed", state="error", expanded=True)
                    st.error(f"Error during ingestion: {str(e)}")
                    logger.error(f"UI Ingestion error: {e}", exc_info=True)
                    
    # File Preview Rendering
    if st.session_state.uploaded_file_path:
        st.caption(f"**Previewing:** `{os.path.basename(st.session_state.uploaded_file_path)}`")
        
        if st.session_state.file_type == "pdf":
            with open(st.session_state.uploaded_file_path, "rb") as f:
                base64_pdf = base64.b64encode(f.read()).decode('utf-8')
            pdf_display = f'<iframe src="data:application/pdf;base64,{base64_pdf}" width="100%" height="700" type="application/pdf"></iframe>'
            st.markdown(pdf_display, unsafe_allow_html=True)
            
        elif st.session_state.file_type == "spreadsheet":
            try:
                if st.session_state.uploaded_file_path.endswith('.csv'):
                    df = pd.read_csv(st.session_state.uploaded_file_path)
                else:
                    df = pd.read_excel(st.session_state.uploaded_file_path)
                st.dataframe(df, use_container_width=True, height=700)
            except Exception as e:
                st.error(f"Could not load an interactive preview for spreadsheet: {e}")
    else:
        st.info("Upload a file above to view it side-by-side with your chat.")


with right_col:
    st.subheader("💬 Assistant")
    
    # A scrollable chat history container fixed precisely to 700px height with a border grouping it nicely
    chat_container = st.container(height=700, border=True)
    
    with chat_container:
        if not st.session_state.messages:
            st.caption("Ask questions about the uploaded document here. The AI will read from the database.")
            
        for message in st.session_state.messages:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])

    if prompt := st.chat_input("Ask a question about the file..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        
        with chat_container:
            with st.chat_message("user"):
                st.markdown(prompt)
                
            with st.chat_message("assistant"):
                with st.spinner("Analyzing your document and generating a thoughtful answer..."):
                    try:
                        answer = st.session_state.pipeline.ask(prompt)
                        st.markdown(answer)
                        st.session_state.messages.append({"role": "assistant", "content": answer})
                    except Exception as e:
                        error_msg = f"Sorry, I encountered an error: {str(e)}"
                        st.error(error_msg)
                        logger.error(f"Error processing question: {e}", exc_info=True)
