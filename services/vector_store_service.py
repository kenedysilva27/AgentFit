from langchain_community.vectorstores import FAISS
from config.settings import embeddings


def init_vector_store():
    try:
        return FAISS.load_local("memory", embeddings, allow_dangerous_deserialization=True)
    except:
        return FAISS.from_texts(["Sistema inicializado"], embeddings)
