"""Accounts and login sessions (ADR-0002)."""

import hashlib
import re
import secrets

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from sqlalchemy import Connection, RowMapping

from skillkraft_core import repositories as repo

SESSION_HOURS = 12
MAX_FAILED_LOGINS = 10
LOCK_MINUTES = 15
ADMIN_PASSWORD_BYTES = 18
# Short everyday words, easy to read out on a call. Learner passwords rely on the sign-in lock (ADR-0009).
WORDS = (
    "apple",
    "maple",
    "river",
    "otter",
    "tiger",
    "lemon",
    "mango",
    "cloud",
    "stone",
    "panda",
    "robin",
    "daisy",
    "coral",
    "amber",
    "cedar",
    "olive",
    "pearl",
    "comet",
    "planet",
    "rocket",
    "garden",
    "forest",
    "meadow",
    "island",
    "harbor",
    "bridge",
    "castle",
    "window",
    "pencil",
    "paper",
    "basket",
    "bottle",
    "candle",
    "button",
    "ladder",
    "mirror",
    "pillow",
    "candy",
    "kettle",
    "spoon",
    "carrot",
    "potato",
    "tomato",
    "banana",
    "cherry",
    "grape",
    "melon",
    "peach",
    "plum",
    "berry",
    "honey",
    "butter",
    "bread",
    "cheese",
    "pasta",
    "rabbit",
    "monkey",
    "zebra",
    "camel",
    "horse",
    "sheep",
    "goat",
    "duck",
    "swan",
    "eagle",
    "parrot",
    "turtle",
    "whale",
    "shark",
    "salmon",
    "crab",
    "frog",
    "lion",
    "bear",
    "wolf",
    "fox",
    "deer",
    "koala",
    "puppy",
    "kitten",
    "sunny",
    "rainy",
    "windy",
    "snowy",
    "breeze",
    "storm",
    "ocean",
    "valley",
    "hill",
    "lake",
    "pond",
    "beach",
    "shell",
    "sand",
    "leaf",
    "tree",
    "rose",
    "lily",
    "tulip",
    "clover",
    "acorn",
    "walnut",
    "drum",
    "flute",
    "violin",
    "piano",
    "guitar",
    "kite",
    "ball",
    "train",
    "truck",
    "boat",
    "bike",
    "wagon",
)
USERNAME = re.compile(r"[a-z0-9][a-z0-9-]{2,29}")
_hasher = PasswordHasher()
# Verified when the name is unknown, so both failures take the same time.
_DUMMY_HASH = _hasher.hash("not-a-real-password")


class TooManyAttempts(Exception):
    pass


def _number() -> int:
    return 10 + secrets.randbelow(90)


def new_username() -> str:
    return f"{secrets.choice(WORDS)}-{_number()}"


def new_password() -> str:
    return f"{secrets.choice(WORDS)}-{secrets.choice(WORDS)}-{_number()}"


def create_user(conn: Connection, username: str, role: str, password: str | None = None) -> str:
    password = password or new_password()
    repo.insert_user(conn, username, _hasher.hash(password), role)
    repo.add_audit(conn, "user_created", username)
    return password


def _unused_username(conn: Connection) -> str:
    while repo.user_by_name(conn, name := new_username()):
        pass
    return name


def create_learners(conn: Connection, count: int) -> list[tuple[str, str]]:
    created = []
    for _ in range(count):
        name = _unused_username(conn)
        created.append((name, create_user(conn, name, "learner")))
    return created


def create_named(conn: Connection, names: list[str]) -> list[tuple[str, str]]:
    """All or nothing: one bad or repeated ID creates no account."""
    if len(set(names)) != len(names) or not all(USERNAME.fullmatch(name) for name in names):
        raise ValueError("user IDs must be different, 3 to 30 characters: a to z, 0 to 9 and hyphens")
    return [(name, create_user(conn, name, "learner")) for name in names]


def reset_password(conn: Connection, user_id: int) -> tuple[str, str] | None:
    user = repo.user_by_id(conn, user_id)
    if user is None:
        return None
    # The trainer can see everyone's work, so that account gets a long password.
    password = secrets.token_urlsafe(ADMIN_PASSWORD_BYTES) if user["role"] == "admin" else new_password()
    repo.set_password(conn, user_id, _hasher.hash(password))
    repo.delete_user_sessions(conn, user_id)
    repo.add_audit(conn, "password_reset", user["username"])
    return user["username"], password


def set_disabled(conn: Connection, user_id: int, disabled: bool) -> None:
    repo.set_disabled(conn, user_id, disabled)
    if disabled:
        repo.delete_user_sessions(conn, user_id)


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _password_matches(password_hash: str, password: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except VerificationError:
        return False


def sign_in(conn: Connection, username: str, password: str, address: str) -> str | None:
    """Return a new session token, or None. The caller commits, so failures are recorded."""
    if repo.recent_events(conn, "login_failed", username, LOCK_MINUTES) >= MAX_FAILED_LOGINS:
        raise TooManyAttempts
    user = repo.user_by_name(conn, username)
    matches = _password_matches(user["password_hash"] if user else _DUMMY_HASH, password)
    if not user or not matches or user["disabled"]:
        repo.add_audit(conn, "login_failed", username, address)
        return None
    token = secrets.token_urlsafe(32)
    repo.insert_session(conn, _hash_token(token), user["id"], secrets.token_urlsafe(32), SESSION_HOURS)
    repo.add_audit(conn, "login", username, address)
    return token


def user_for_token(conn: Connection, token: str) -> RowMapping | None:
    return repo.session_user(conn, _hash_token(token))


def sign_out(conn: Connection, token: str) -> None:
    repo.delete_session(conn, _hash_token(token))
