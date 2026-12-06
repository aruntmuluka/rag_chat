import os
from dataclasses import dataclass
from dotenv import load_dotenv
from openai import OpenAI

from raun_chat.db import get_history, save_message
from raun_chat.ingest import embed, get_index
from raun_chat.prompts.answer import ANSWER_PROMPT
from raun_chat.prompts.condense import CONDENSE_PROMPT

load_dotenv()

client = OpenAI()

model = 'gpt-4.1-mini'
history_limit = 10
top_k = 5
min_score = 0.2

@dataclass
class Answer:
    reply: str
    question: str
    sources: list[dict]
    
def complete_chat(messages: list[dict]) -> str:
    res = client.chat.completions.create(model=model, messages=messages)
    return res.choices[0].message.content.strip()

def summarize_que(ques: str, hist: list[dict]) -> str:
    if not hist:
        return ques
    convo = "\n".join(f"{m['role']}: {m['content']}" for m in hist)

    return complete_chat([
        {"role": "system", "content": CONDENSE_PROMPT},
        {"role": "user", "content": f"Conversation: \n{convo}\n\nfollow-up question: {ques}"}
    ])
    
def retrieve(query: str, top_k: int = top_k) -> list[dict]:
    res = get_index().query(vector=embed([query])[0], top_k=top_k, include_metadata=True)
    
    return [
        {
            "text": m.metadata["text"],
            "source" : m.metadata["source"],
            "page": int(m.metadata["page"]),
            "score": m.score
        }
        for m in res.matches if m.score >= min_score
    ]
    
def format_content(chunks: list[dict]) -> str:
    if not chunks:
        return "(no relevant context found)"
    return "\n\n".join(f"[{c['source']} p.{c['page']}]\n{c['text']}" for c in chunks)


def answer(session_id: int, ques: str) -> Answer:
    history = get_history(session_id, history_limit)
    sum_ques = summarize_que(ques, history)
    chunks = retrieve(sum_ques)
    
    messages = [
        {"role": "system", "content": ANSWER_PROMPT.format(context=format_content(chunks))},
        *history,
        {"role": "user", "content": ques}
    ]
    
    ans = complete_chat(messages)
    
    save_message(session_id, "user", ques)
    save_message(session_id, "assistant", ans)
    
    return Answer(ans, sum_ques, chunks)

if __name__ == '__main__':
    import uuid
    
    session_id = f"u-{uuid.uuid4()}"
    print("Session ID: ", session_id)
    
    while q := input("\nyou> ").strip():
        a = answer(session_id, q)
        print(f"  (search: {a.question})")
        print(f"raun> {a.reply}")
        print("  sources:", ", ".join(f"{s['source']} p.{s['page']} ({s['score']:.2f})" for s in a.sources) or "none")