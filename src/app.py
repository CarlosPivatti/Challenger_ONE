import streamlit as st
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

from langchain_huggingface import HuggingFaceEmbeddings
from langchain_huggingface import HuggingFaceEndpoint
from langchain_community.vectorstores import FAISS
from dotenv import load_dotenv
from scope import is_safety_query

# Carregar variáveis de ambiente (necessário para o Token do HuggingFace se usar API externa)
load_dotenv()

# Configuração da página
st.set_page_config(page_title="Agente de Segurança do Trabalho", layout="wide")

st.title("🛡️ Agente IA: Segurança do Trabalho")
st.markdown("Este agente responde perguntas baseadas nas normas e procedimentos de segurança da empresa.")

LOG_DIR = Path(__file__).resolve().parent.parent / "logs"
LOG_FILE = LOG_DIR / "interactions.jsonl"

with st.sidebar:
    use_web = st.checkbox("Complementar com busca na web", value=False)
    st.caption("Use a web apenas para complementar os documentos locais. Verifique normas e fontes oficiais.")

# 1. Carregar o banco vetorial
@st.cache_resource
def load_vector_db():
    embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
    vector_db = FAISS.load_local("vector_db/faiss_index", embeddings, allow_dangerous_deserialization=True)
    return vector_db

with st.spinner("Carregando a base de segurança..."):
    vector_db = load_vector_db()


@st.cache_data(show_spinner=False)
def search_documents(query, _vector_db):
    """Recupera apenas trechos relevantes e conserva os metadados das fontes."""
    results = _vector_db.similarity_search_with_relevance_scores(query, k=4)
    relevant = []
    for document, score in results:
        if score >= 0.15:
            relevant.append(
                {
                    "content": document.page_content,
                    "score": round(float(score), 3),
                    "metadata": document.metadata,
                }
            )
    return relevant[:3]


@st.cache_resource
def load_llm():
    token = os.getenv("HF_TOKEN")
    if not token:
        return None
    return HuggingFaceEndpoint(
        repo_id=os.getenv("HF_MODEL", "Qwen/Qwen2.5-1.5B-Instruct"),
        max_new_tokens=256,
        temperature=0.1,
        huggingfacehub_api_token=token,
    )


def source_label(metadata):
    source = metadata.get("source_file", metadata.get("source", "fonte desconhecida"))
    page = metadata.get("page_label")
    return f"{source}, página {page}" if page else source


def generate_answer(query, documents):
    if not documents:
        return "Não encontrei informação suficiente nos documentos disponíveis para responder a essa pergunta."

    context = "\n\n".join(
        f"[Fonte: {source_label(item['metadata'])}]\n{item['content']}"
        for item in documents
    )
    llm = load_llm()
    if llm:
        prompt = (
            "Você é um assistente exclusivo de Segurança do Trabalho. "
            "Responda em português do Brasil, de forma objetiva, usando somente o contexto. "
            "Se a pergunta não for sobre Segurança do Trabalho, recuse educadamente. "
            "Não invente informações. Se o contexto não for suficiente, diga isso. "
            "Não inclua fontes que não estejam no contexto.\n\n"
            f"Contexto:\n{context}\n\nPergunta: {query}\nResposta:"
        )
        try:
            return llm.invoke(prompt).strip()
        except Exception:
            pass
    return "\n\n".join(item["content"] for item in documents)


def write_log(query, response, documents, web_results, duration_ms):
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "query": query,
        "response": response,
        "duration_ms": round(duration_ms, 2),
        "sources": [source_label(item["metadata"]) for item in documents],
        "web_sources": [item["url"] for item in web_results],
    }
    with LOG_FILE.open("a", encoding="utf-8") as log_file:
        log_file.write(json.dumps(entry, ensure_ascii=False) + "\n")


@st.cache_data(ttl=900, show_spinner=False)
def search_web(query):
    """Consulta resultados públicos e retorna somente título, resumo e URL."""
    try:
        from ddgs import DDGS

        return [
            {
                "title": result.get("title", "Sem título"),
                "snippet": result.get("body", "Sem resumo disponível."),
                "url": result.get("href", ""),
            }
            for result in DDGS().text(
                f"segurança do trabalho {query}", max_results=3
            )
        ]
    except Exception:
        return []

# Interface de Chat
if "messages" not in st.session_state:
    st.session_state.messages = []

# Mostrar histórico
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Entrada do usuário
if prompt := st.chat_input("Como posso ajudar com a segurança hoje?"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        started_at = time.perf_counter()
        in_scope = is_safety_query(prompt)
        results = search_documents(prompt, vector_db) if in_scope else []
        response = generate_answer(prompt, results) if in_scope else (
            "Posso responder apenas perguntas relacionadas à Segurança do Trabalho, "
            "como riscos ocupacionais, EPIs, NRs, prevenção de acidentes e ergonomia."
        )
        web_results = []

        if use_web and in_scope:
            web_results = search_web(prompt)
            if web_results:
                response += "\n\n**Complemento da web:**\n"
                for result in web_results:
                    response += f"- **{result['title']}**: {result['snippet']}\n  Fonte: {result['url']}\n"
            else:
                response += "\n\nNão foi possível consultar a web neste momento."

        st.markdown(response)
        if results:
            with st.expander("Fontes consultadas"):
                for item in results:
                    st.markdown(
                        f"- `{source_label(item['metadata'])}` "
                        f"(relevância: {item['score']})"
                    )
        duration_ms = (time.perf_counter() - started_at) * 1000
        write_log(prompt, response, results, web_results, duration_ms)
        st.caption(f"Tempo de resposta: {duration_ms:.0f} ms")
        feedback_key = f"feedback_{len(st.session_state.messages)}"
        feedback_left, feedback_right = st.columns(2)
        with feedback_left:
            if st.button("Resposta útil", key=f"positive_{feedback_key}"):
                st.session_state[feedback_key] = "positivo"
        with feedback_right:
            if st.button("Precisa melhorar", key=f"negative_{feedback_key}"):
                st.session_state[feedback_key] = "negativo"
        if feedback_key in st.session_state:
            st.caption("Feedback registrado para melhoria do agente.")
        st.session_state.messages.append({"role": "assistant", "content": response})
