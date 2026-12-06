# Raun Chat

A chat app that answers questions about your own PDF documents, with source citations.

Built with Python, uv, Streamlit, OpenAI, Pinecone, and Supabase (Postgres).

## How It Works

PDFs are split into chunks, embedded with OpenAI, and stored in Pinecone. For each question, follow-ups are rewritten using the chat history, the most relevant chunks are retrieved, and OpenAI answers from them while the conversation is saved in Supabase.

## Setup

### 1. Clone and install

```bash
git clone <your-repo-url>
cd raun-chat
uv sync
```

### 2. Configure environment variables

Copy the template and fill in your keys:

```bash
cp sample.env .env
```

On Windows PowerShell use `Copy-Item sample.env .env`.

For `SUPABASE_DB_URL`, open your Supabase project, click Connect, and copy the Session pooler URI (port 5432). URL-encode any special characters in the password.

### 3. Create the chat history table

In Supabase, open the SQL Editor and run:

```sql
create table if not exists chat_messages (
  id          bigserial primary key,
  session_id  text not null,
  role        text not null check (role in ('user', 'assistant')),
  content     text not null,
  created_at  timestamptz not null default now()
);

create index if not exists idx_chat_session on chat_messages (session_id, id);

alter table chat_messages enable row level security;
```

### 4. Add documents and ingest them

Put your PDF files in `sample_docs/`, then run:

```bash
uv run python -m raun_chat.ingest
```

## Run

```bash
uv run streamlit run src/raun_chat/app.py
```

Open http://localhost:8501 in your browser.
