"""
In-memory session store for conversation history.
Production: replace with Redis or a database.
"""

from __future__ import annotations
from collections import defaultdict, deque
from typing import List, Dict
from datetime import datetime
from app.config import settings
from app.utils.logger import get_logger

logger = get_logger("memory")

# sessionId -> deque of {user, assistant, timestamp}
_sessions: Dict[str, deque] = defaultdict(lambda: deque(maxlen=settings.max_history_pairs))


def get_history(session_id: str) -> List[dict]:
    return list(_sessions[session_id])


def add_turn(session_id: str, user_msg: str, assistant_msg: str) -> None:
    _sessions[session_id].append({
        "user": user_msg,
        "assistant": assistant_msg,
        "timestamp": datetime.utcnow().isoformat(),
    })
    logger.debug(f"Session {session_id}: {len(_sessions[session_id])} turns stored")


def clear_session(session_id: str) -> None:
    _sessions[session_id].clear()
    logger.info(f"Session {session_id} cleared.")


def list_sessions() -> List[str]:
    return list(_sessions.keys())
