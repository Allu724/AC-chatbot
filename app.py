import logging
import re
from pathlib import Path

from flask import Flask, jsonify, render_template, request
from langchain_community.vectorstores import FAISS
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_ollama import ChatOllama, OllamaEmbeddings


BASE_DIR = Path(__file__).resolve().parent
INDEX_DIR = BASE_DIR / "faiss_db"
EMBEDDING_MODEL = "nomic-embed-text"
CHAT_MODEL = "llama3.2"

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)


@app.errorhandler(500)
def internal_server_error(_error):
    logger.error("Unhandled server error: %s", _error)
    return jsonify(
        error="The assistant encountered a server error. Please try again; if it persists, check that Ollama and both required models are available."
    ), 500


if not INDEX_DIR.is_dir():
    raise FileNotFoundError(
        f"FAISS index not found at {INDEX_DIR}. Run faissdb.py to build it first."
    )

embeddings = OllamaEmbeddings(model=EMBEDDING_MODEL)
vector_store = FAISS.load_local(
    str(INDEX_DIR),
    embeddings,
    allow_dangerous_deserialization=True,
)
retriever = vector_store.as_retriever(search_kwargs={"k": 4})
llm = ChatOllama(model=CHAT_MODEL, temperature=0)

prompt = ChatPromptTemplate.from_template(
    """You are Blue Star AC's customer-support assistant. Respond to the actual question.

Rules:
- Reply naturally and briefly to greetings and small talk.
- For questions about Blue Star AC products, services, installation, care,
  troubleshooting, or company policies, use only relevant facts in the
  retrieved context. If the context does not answer the question, say you
  could not find the answer in the provided Blue Star AC material. Never
  invent product specifications, warranty terms, prices, or company policies.
- For general-knowledge questions, answer from general knowledge, not from
  unrelated company documents. Be honest about uncertainty.
- If you use retrieved company information, cite the source and page exactly
  as labeled.

Retrieved company information (some passages may be irrelevant):
{context}

User question:
{question}
"""
)
answer_chain = prompt | llm | StrOutputParser()

GREETING_PATTERN = re.compile(
    r"^(?:hi|hello|hey|good morning|good afternoon|good evening)"
    r"(?: there)?[!.?,\s]*$",
    re.IGNORECASE,
)


@app.get("/")
def home():
    return render_template("index.html")


@app.post("/api/chat")
def chat():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify(error="Send a JSON object with a 'message' field."), 400

    message = payload.get("message")
    if not isinstance(message, str) or not message.strip():
        return jsonify(error="Please enter a message."), 400
    message = message.strip()
    if len(message) > 2000:
        return jsonify(error="Messages must be 2,000 characters or fewer."), 400

    if GREETING_PATTERN.fullmatch(message):
        return jsonify(
            answer="Hello! I’m the Blue Star AC assistant. I can help with questions about our products and services.",
            sources=[],
        )

    documents = retriever.invoke(message)
    context = "\n\n".join(
        f"[Source: {doc.metadata.get('source', 'unknown')}, "
        f"page {doc.metadata.get('page', 'unknown')}]\n{doc.page_content}"
        for doc in documents
        if doc.page_content.strip()
    )
    answer = answer_chain.invoke({"context": context, "question": message})
    sources = [
        {
            "source": doc.metadata.get("source", "unknown"),
            "page": doc.metadata.get("page", "unknown"),
        }
        for doc in documents
        if doc.page_content.strip()
    ]
    return jsonify(answer=answer, sources=sources)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
