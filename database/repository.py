def create_session(conn):
    with conn:
        # Set explicitly: databases created earlier keep the old column default.
        cursor = conn.execute("INSERT INTO sessions (system_prompt) VALUES ('')")
    return get_session(conn, cursor.lastrowid)


def list_sessions(conn):
    # Order by id: created_at has only one-second resolution.
    rows = conn.execute("SELECT * FROM sessions ORDER BY pinned DESC, id DESC")
    return [dict(row) for row in rows]


def get_session(conn, session_id):
    row = conn.execute(
        "SELECT * FROM sessions WHERE id = ?", (session_id,)
    ).fetchone()
    return dict(row) if row else None


def update_session_settings(
    conn, session_id, title, system_prompt, temperature, max_tokens, model
):
    with conn:
        conn.execute(
            "UPDATE sessions SET title = ?, system_prompt = ?, "
            "temperature = ?, max_tokens = ?, model = ? WHERE id = ?",
            (title, system_prompt, temperature, max_tokens, model, session_id),
        )
    return get_session(conn, session_id)


def rename_session(conn, session_id, title):
    with conn:
        conn.execute(
            "UPDATE sessions SET title = ? WHERE id = ?", (title, session_id)
        )
    return get_session(conn, session_id)


def set_pinned(conn, session_id, pinned):
    with conn:
        conn.execute(
            "UPDATE sessions SET pinned = ? WHERE id = ?", (pinned, session_id)
        )
    return get_session(conn, session_id)


def delete_session(conn, session_id):
    # Messages first: the foreign key has no cascade.
    with conn:
        conn.execute("DELETE FROM messages WHERE session_id = ?", (session_id,))
        conn.execute("DELETE FROM sessions WHERE id = ?", (session_id,))


def add_message(conn, session_id, role, content, reply_to=None):
    with conn:
        cursor = conn.execute(
            "INSERT INTO messages (session_id, role, content, reply_to) "
            "VALUES (?, ?, ?, ?)",
            (session_id, role, content, reply_to),
        )
    row = conn.execute(
        "SELECT * FROM messages WHERE id = ?", (cursor.lastrowid,)
    ).fetchone()
    return dict(row)


def update_exchange(conn, session_id, message_id, text, reply):
    """Change one question and its reply in place. Other messages are untouched."""
    messages = get_messages(conn, session_id)
    index = next(i for i, m in enumerate(messages) if m["id"] == message_id)
    after = messages[index + 1 : index + 2]
    with conn:
        conn.execute(
            "UPDATE messages SET content = ? WHERE id = ?", (text, message_id)
        )
        if after and after[0]["role"] == "assistant":
            conn.execute(
                "UPDATE messages SET content = ? WHERE id = ?", (reply, after[0]["id"])
            )
        else:
            conn.execute(
                "INSERT INTO messages (session_id, role, content, reply_to) "
                "VALUES (?, 'assistant', ?, ?)",
                (session_id, reply, message_id),
            )


def get_messages(conn, session_id):
    # A reply added later sorts directly below its question, not by its own id.
    rows = conn.execute(
        "SELECT * FROM messages WHERE session_id = ? "
        "ORDER BY COALESCE(reply_to, id), id",
        (session_id,),
    )
    return [dict(row) for row in rows]
