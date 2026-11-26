"""Step 1 check: confirms your OpenAI key works for both chat and embeddings."""
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()  # reads OPENAI_API_KEY from the .env file
client = OpenAI()

reply = client.responses.create(
    model="gpt-6.1-terra",
    input="Reply with exactly: setup works",
)
print("Chat      :", reply.output_text)

emb = client.embeddings.create(
    model="text-embedding-3-small",
    input="def hello(): return 'world'",
)
print("Embedding :", len(emb.data[0].embedding), "dimensions")
