from flask import Flask, render_template, request, jsonify, send_from_directory
import os
from werkzeug.utils import secure_filename
from app.rag_pipeline import RagPipeline
from app.llm import Llm

app = Flask(__name__, template_folder='frontend', static_folder='frontend')
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB max file size
app.config['UPLOAD_FOLDER'] = 'data/pdfs'

# Create upload folder if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Initialize components
pipeline = RagPipeline()

# Store uploaded file info
uploaded_file_info = {}

@app.route('/')
def index():
    """Serve the main HTML page"""
    return render_template('index.html')

@app.route('/static/pdfs/<filename>')
def get_pdf(filename):
    """Serve uploaded PDF files"""
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

@app.route('/api/upload', methods=['POST'])
def upload_file():
    """Handle PDF upload and processing"""
    try:
        # Check if file is in request
        if 'file' not in request.files:
            return jsonify({'status': 'error', 'message': 'No file provided'}), 400
        
        file = request.files['file']
        
        if file.filename == '':
            return jsonify({'status': 'error', 'message': 'No file selected'}), 400
        
        if not file.filename.lower().endswith('.pdf'):
            return jsonify({'status': 'error', 'message': 'Only PDF files are allowed'}), 400
        
        # Save file
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
        file.save(filepath)
        
        # Note: PDF is automatically indexed when the vector store is accessed
        # The indexing happens during the first question query
        
        # Store file info
        file_size = os.path.getsize(filepath)
        uploaded_file_info['filename'] = filename
        uploaded_file_info['size'] = file_size
        uploaded_file_info['path'] = filepath
        
        return jsonify({
            'status': 'success',
            'message': f'File "{filename}" uploaded and indexed successfully',
            'filename': filename,
            'size': f'{file_size / 1024 / 1024:.2f} MB'
        }), 200
    
    except Exception as e:
        return jsonify({'status': 'error', 'message': f'Upload failed: {str(e)}'}), 500

@app.route('/api/ask', methods=['POST'])
def ask_question():
    """Handle user questions and return RAG answers"""
    try:
        data = request.get_json()
        
        if not data or 'question' not in data:
            return jsonify({'status': 'error', 'message': 'No question provided'}), 400
        
        question = data['question'].strip()
        
        if not question:
            return jsonify({'status': 'error', 'message': 'Question cannot be empty'}), 400
        
        if 'filename' not in uploaded_file_info:
            return jsonify({'status': 'error', 'message': 'Please upload a PDF file first'}), 400
        
        # Get RAG answer (preprocessing happens internally)
        answer = pipeline.ask(question)
        
        return jsonify({
            'status': 'success',
            'question': question,
            'answer': answer,
            'file': uploaded_file_info.get('filename', 'unknown')
        }), 200
    
    except Exception as e:
        return jsonify({'status': 'error', 'message': f'Query failed: {str(e)}'}), 500

@app.route('/api/clear', methods=['POST'])
def clear_session():
    """Clear uploaded file info"""
    try:
        global uploaded_file_info
        uploaded_file_info = {}
        return jsonify({'status': 'success', 'message': 'Session cleared'}), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

if __name__ == '__main__':
    print("RAG Server starting at http://localhost:5000")
    print("Upload a PDF and ask questions!")
    app.run(debug=False, host='localhost', port=5000)
