from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import pdfplumber
import os
from groq import Groq
from dotenv import load_dotenv

# ==========================
# LOAD ENV FILE
# ==========================
load_dotenv()

# ==========================
# APP SETUP
# ==========================
app = Flask(__name__, static_folder="frontend")
CORS(app)

# ==========================
# GROQ CLIENT
# ==========================
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# ==========================
# GLOBAL STORAGE
# ==========================
pdf_text = ""

# ==========================
# PDF TEXT EXTRACTION
# ==========================
def extract_text(pdf_file):
    text = ""

    with pdfplumber.open(pdf_file) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"

    return text

# ==========================
# ROUTES
# ==========================
@app.route("/")
def home():
    return send_from_directory("frontend", "index.html")

@app.route("/upload", methods=["POST"])
def upload_pdf():
    global pdf_text

    file = request.files.get("file")

    if not file:
        return jsonify({"error": "No file uploaded"}), 400

    pdf_text = extract_text(file)

    if not pdf_text.strip():
        return jsonify({"error": "No readable text found in PDF"}), 400

    return jsonify({
        "message": "PDF uploaded successfully",
        "characters": len(pdf_text)
    })

@app.route("/chat", methods=["POST"])
def chat():
    global pdf_text

    if not pdf_text.strip():
        return jsonify({"error": "Upload PDF first"}), 400

    data = request.get_json()
    question = data.get("question", "").strip()

    if not question:
        return jsonify({"error": "Question required"}), 400

    context = pdf_text[:8000]

    prompt = f"""
You are a helpful AI PDF assistant.

Answer the question using ONLY the PDF text given below.

PDF Text:
{context}

Question:
{question}

Answer:
"""

    response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[
            {"role": "user", "content": prompt}
        ],
        temperature=0.3
    )

    answer = response.choices[0].message.content

    return jsonify({"answer": answer})

# ==========================
# RUN SERVER
# ==========================
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port, debug=False)