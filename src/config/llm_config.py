import os
from dotenv import load_dotenv

load_dotenv()

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "anthropic")
LLM_MODEL    = os.getenv("LLM_MODEL", "claude-haiku-4-5-20251001")
EMBED_MODEL  = os.getenv("EMBED_MODEL", "text-embedding-3-small")


def get_llm(temperature: float = 0.0):
    if LLM_PROVIDER == "ollama":
        from langchain_ollama import ChatOllama
        return ChatOllama(model=LLM_MODEL, temperature=temperature)
    elif LLM_PROVIDER == "anthropic":
        from langchain_anthropic import ChatAnthropic
        return ChatAnthropic(model=LLM_MODEL, temperature=temperature)
    else:
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(model=LLM_MODEL, temperature=temperature)


def get_embeddings():
    # Anthropic doesn't have its own embedding model,
    # so we fall back to OpenAI embeddings or Ollama
    embed_provider = os.getenv("EMBED_PROVIDER", LLM_PROVIDER)
    if embed_provider == "ollama":
        from langchain_ollama import OllamaEmbeddings
        return OllamaEmbeddings(model=os.getenv("EMBED_MODEL", "nomic-embed-text"))
    else:
        from langchain_openai import OpenAIEmbeddings
        return OpenAIEmbeddings(model=EMBED_MODEL)
