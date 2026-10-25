import re

from app.core.security import (
    generate_session_token,
    hash_session_token
)

# Create

# Session Token

def test_session_token():
    """
    Test
    1. Session token is generated and has correct length
    2. Session token is URL-safe
    """
    
    token = generate_session_token()

    assert re.fullmatch(r"[A-Za-z0-9_-]{43}", token) is not None
    
def test_session_tokens_are_distinct():
    """
    Test
    1. Two generated session tokens are distinct
    """
    
    first_token = generate_session_token()
    second_token = generate_session_token()

    assert first_token != second_token
    
# Hash of Session Token
    
def test_hash_session_token():
    """
    Test
    1. Session token is hashed and has correct length
    2. Hash is hexadecimal
    """
    
    token = generate_session_token()
    stored_hash = hash_session_token(token)

    assert len(stored_hash) == 64
    assert set(stored_hash) <= set("0123456789abcdef")

def test_session_token_hash():
    """
    Test
    1. The same token produces the same hash
    2. Different tokens produce different hashes
    """

    first_token = generate_session_token()
    second_token = generate_session_token()

    assert hash_session_token(first_token) == hash_session_token(first_token)
    assert hash_session_token(first_token) != hash_session_token(second_token)