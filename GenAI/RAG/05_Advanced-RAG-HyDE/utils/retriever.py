# utils/retriever.py
import os
import yaml
from dotenv import load_dotenv

from langchain_community.vectorstores import FAISS
from langchain_openai import OpenAIEmbeddings
from langchain_google_genai import GoogleGenerativeAIEmbeddings

load_dotenv()


def load_config(path="config.yaml"):
    with open(path, "r") as f:
        return yaml.safe_load(f)


def get_embedding_model(provider, config):
    if provider == "openai":
        return OpenAIEmbeddings(model=config["embedding"]["openai_model"])
    elif provider == "gemini":
        return GoogleGenerativeAIEmbeddings(model=config["embedding"]["gemini_model"])
    else:
        raise ValueError("Provider must be one of: openai | gemini")


def get_index_path(provider, config):
    if provider == "openai":
        return config["vectordb"]["faiss_openai"]
    else:
        return config["vectordb"]["faiss_gemini"]


def create_retriever(chunks, provider, config):
    index_path = get_index_path(provider, config)
    embedding_model = get_embedding_model(provider, config)

    os.makedirs(index_path, exist_ok=True)

    vectorstore = FAISS.from_documents(chunks, embedding_model)
    vectorstore.save_local(index_path)

    print(f"✅ Created new FAISS index ({provider}) at: {index_path}")
    return vectorstore.as_retriever(search_kwargs={"k": config["retrieval"]["top_k"]})


def load_retriever(provider, config):
    index_path = get_index_path(provider, config)
    embedding_model = get_embedding_model(provider, config)

    vectorstore = FAISS.load_local(
        index_path,
        embedding_model,
        allow_dangerous_deserialization=True
    )

    print(f"✅ Loaded FAISS index ({provider}) from: {index_path}")
    return vectorstore.as_retriever(search_kwargs={"k": config["retrieval"]["top_k"]})


def get_retriever(config, chunks_if_needed=None):
    provider = config["llm"]["provider"]
    index_path = get_index_path(provider, config)

    if not os.path.exists(index_path):
        print(f"⚠️ No FAISS index found for provider '{provider}'. Creating one...\n")

        if chunks_if_needed is None:
            raise RuntimeError(
                "Chunks not provided. The caller must supply chunks when index doesn't exist."
            )

        return create_retriever(chunks_if_needed, provider, config)

    return load_retriever(provider, config)
