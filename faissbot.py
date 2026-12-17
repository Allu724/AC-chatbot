################################# New File ################################# 


from langchain_ollama import OllamaEmbeddings, ChatOllama
from langchain_community.vectorstores import FAISS
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

# STEP 1: Load the saved FAISS index (same embedding model as build_faiss.py)
embeddings = OllamaEmbeddings(model="nomic-embed-text")
db = FAISS.load_local("faiss_db", embeddings,
                      allow_dangerous_deserialization=True)
retriever = db.as_retriever(search_kwargs={"k": 4})
print("Chunks in database:", db.index.ntotal)

# STEP 2: The LLM and the prompt
llm = ChatOllama(model="llama3.2", temperature=0)

prompt = ChatPromptTemplate.from_template("""
You are a helpful assistant. Answer the user's actual question; do not treat an
empty or irrelevant context as a reason to reject greetings or general questions.

Use these rules:
- For greetings and small talk, respond naturally and briefly.
- For questions about the indexed manual or institution-specific details, use
  only information supported by the context. If it is not supported, say that
  you could not find it in the provided material; do not guess.
- For other general-knowledge questions, answer from your general knowledge.
  Be clear when the answer is not based on the provided material and state
  uncertainty when appropriate.
- When using the context, cite the source and page shown with the relevant text.

Retrieved context (may be irrelevant to the question):
{context}

Question: {question}
""")

chain = prompt | llm | StrOutputParser()

# STEP 3: Chat loop
print("\nAssistant ready! Type 'exit' to stop.\n")

while True:
    question = input("You: ").strip()
    if question.lower() in {"exit", "quit", "bye"}:
        print("Bot: Goodbye!")
        break
    if not question:
        continue

    docs = retriever.invoke(question)
    context = "\n\n".join(
        f"[Source: {doc.metadata.get('source', 'unknown')}, "
        f"page {doc.metadata.get('page', 'unknown')}]\n{doc.page_content}"
        for doc in docs
    )

    answer = chain.invoke({"context": context, "question": question})
    print("Bot:", answer)

    print("Retrieved pages (may not be relevant):", ", ".join(
        f"{d.metadata.get('source', 'unknown')} (page {d.metadata.get('page', 'unknown')})"
        for d in docs
    ))
    print()