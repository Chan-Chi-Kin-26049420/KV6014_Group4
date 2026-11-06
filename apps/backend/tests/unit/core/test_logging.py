import logging

from app.core.logging import RedactQueryFilter

# Read

def test_access_log_line_is_redacted():
    """
    Test
    1. An access log record keeps its other values but loses the code
    """

    record = logging.LogRecord(
        "uvicorn.access", logging.INFO, __file__, 1,
        '%s - "%s %s HTTP/%s" %d',
        ("127.0.0.1:5000", "GET", "/auth/github/callback?code=secret-code&state=s", "1.1", 302),
        None
    )

    assert RedactQueryFilter().filter(record) is True
    assert record.getMessage() == '127.0.0.1:5000 - "GET /auth/github/callback?code=[hidden]&state=[hidden] HTTP/1.1" 302'
    assert "secret-code" not in record.getMessage()
