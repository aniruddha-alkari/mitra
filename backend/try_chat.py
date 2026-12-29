"""Manual check against the real Groq API: python -m backend.try_chat"""

from backend.groq_service import get_reply
from database import repository
from database.connection import get_connection


def main():
    conn = get_connection()
    session = repository.create_session(conn)
    conn.close()

    for message in ["Hi, my name is Asha.", "What is my name?"]:
        print(f"You: {message}")
        print(f"Mitra: {get_reply(session['id'], message)}")


if __name__ == "__main__":
    main()
