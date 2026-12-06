import os

import psycopg
from dotenv import load_dotenv

load_dotenv()

DB_URL = os.environ["SUPABASE_DB_URL"]

def get_conn():
    return psycopg.connect(DB_URL, autocommit=True, prepare_threshold=None)

def save_message(session_id: str, role: str, content: str):
    with get_conn() as conn:
        conn.execute("insert into chat_messages (session_id, role, content) values (%s, %s, %s)", (session_id, role, content))
        
def get_history(session_id: str, limit: int = 10) -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            "select role, content from chat_messages "
            "where session_id = %s order by id desc limit %s",
            (session_id, limit),
        ).fetchall()
    return [{"role": r, "content": c} for r, c in reversed(rows)]


def list_sessions(limit: int = 20):
    
    with get_conn() as conn:
        return conn.execute(
            """
            select session_id,
            min(created_at) as started,
            (array_agg(content order by id))[1] as first_msg
            from chat_messages where role = 'user' group by session_id order by started desc limit %s
            """,
            (limit,),
        ).fetchall()
        
def delete_session(session_id: str):
    with get_conn() as conn:
        conn.execute("delete from chat_messages where session_id = %s", (session_id, ))