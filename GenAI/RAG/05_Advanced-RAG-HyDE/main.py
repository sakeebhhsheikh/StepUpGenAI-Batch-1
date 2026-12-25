import yaml
from dotenv import load_dotenv
import os

import warnings
warnings.filterwarnings('ignore')

# Load environment variables
load_dotenv()

# Load config.yaml
with open("./GenAI/RAG/05_Advanced-RAG-HyDE/config.yaml", "r") as f:
    config = yaml.safe_load(f)

print("✅ Environment loaded successfully")
print("✅ LLM Provider:", config["llm"]["provider"])
print("✅ OpenAI Key exists:", "OPENAI_API_KEY" in os.environ)
print("✅ Google Key exists:", "GOOGLE_API_KEY" in os.environ)

# # Test-2: Loader

# from utils.loader import load_and_chunk_docs

# chunks = load_and_chunk_docs("./data/raw/insurance_docs", chunk_size=80, chunk_overlap=20)
# print(f"First chunk sample:\n{chunks[0].page_content[:150]}...")
# print(f"Total chunks created: {len(chunks)}")

# # Test-3: Retriever
 
# from utils.loader import load_and_chunk_docs
# from utils.retriever import create_retriever, load_retriever, load_config

# config = load_config("./GenAI/RAG/05_Advanced-RAG-HyDE/config.yaml")

# chunks = load_and_chunk_docs("./data/raw/insurance_docs")

# # create or load provider-specific FAISS
# retriever = create_retriever(chunks, provider=config["llm"]["provider"], config=config)

# # load again to verify
# retriever = load_retriever(provider=config["llm"]["provider"], config=config)


# # Test-4: Query Re-writer

# from utils.query_rewriter import rewrite_query
# import yaml

# # Confirm config is read correctly
# with open("config.yaml") as f:
#     print("✅ Loaded config:", yaml.safe_load(f)["llm"])

# query = "cashless policy?"

# rewritten = rewrite_query(query)
# print("\n🔁 Rewritten Query:\n", rewritten)

# # Test-5: hyde-generator

# from utils.hyde_generator import generate_hyde_embedding

# query = "cashless policy?"
# embedding = generate_hyde_embedding(query)

# print("\n✅ Embedding shape:", embedding.shape)
# print("✅ Example values:", embedding[:5])