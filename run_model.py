"""Smoke test for Azure OpenAI chat + embeddings."""

from dotenv import load_dotenv
import os

from openai import AzureOpenAI

load_dotenv()

client = AzureOpenAI(
    api_key=os.getenv("OPENAI_API_KEY"),
    azure_endpoint=os.getenv("OPENAI_BASE_URL"),
    api_version="2024-12-01-preview",
)

response = client.chat.completions.create(
    model=os.getenv("OPENAI_DEPLOYMENT"),
    messages=[{"role": "user", "content": "Say hello in one sentence."}],
)
print("Chat:", response.choices[0].message.content)

emb = client.embeddings.create(
    model=os.getenv("OPENAI_EMBEDDING_DEPLOYMENT"),
    input="test embedding string",
)
print("Embedding dims:", len(emb.data[0].embedding))
