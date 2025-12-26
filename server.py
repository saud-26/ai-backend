import os
import base64
from flask import Flask, request, jsonify
from flask_cors import CORS
from groq import Groq
import PyPDF2

app = Flask(__name__)
CORS(app)

# Initialize Groq Client
# Render will provide the key via Environment Variables
client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

def extract_text_from_pdf(file_storage):
    try:
        pdf_reader = PyPDF2.PdfReader(file_storage)
        text = ""
        for page in pdf_reader.pages:
            text += page.extract_text() + "\n"
        return text
    except:
        return ""

@app.route('/chat', methods=['POST'])
def chat():
    try:
        user_message = request.form.get('message', '')
        uploaded_files = request.files.getlist('files')
        
        # Prepare content for Groq
        # Groq expects a list of content parts (text, images)
        content_parts = []
        
        # 1. Add Text/PDF content first
        context_text = ""
        for file in uploaded_files:
            filename = file.filename.lower()
            if filename.endswith('.pdf'):
                context_text += f"\n--- PDF: {filename} ---\n{extract_text_from_pdf(file)}\n"
            elif filename.endswith(('.txt', '.py', '.js', '.html', '.css', '.md')):
                context_text += f"\n--- CODE: {filename} ---\n{file.read().decode('utf-8', errors='ignore')}\n"
        
        if context_text:
            user_message = f"Analyze these files:\n{context_text}\n\nQuestion: {user_message}"

        content_parts.append({"type": "text", "text": user_message})

        # 2. Add Images (Convert to Base64 for Groq)
        for file in uploaded_files:
            file.seek(0) # Reset pointer
            filename = file.filename.lower()
            if filename.endswith(('.png', '.jpg', '.jpeg', '.webp')):
                base64_image = base64.b64encode(file.read()).decode('utf-8')
                content_parts.append({
                    "type": "image_url",
                    "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}
                })

        # 3. Send to Groq
        chat_completion = client.chat.completions.create(
            messages=[
                {
                    "role": "user",
                    "content": content_parts,
                }
            ],
            # Use Llama 3.2 Vision model (Free & Fast)
            model="llama-3.2-11b-vision-preview", 
        )

        return jsonify({'reply': chat_completion.choices[0].message.content})

    except Exception as e:
        print(f"Error: {e}")
        return jsonify({'reply': f"Server Error: {str(e)}"}), 500

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)