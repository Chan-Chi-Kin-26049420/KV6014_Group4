import logging
import re

# Sign-in codes and state in addresses work like short-lived passwords
SECRET_QUERY = re.compile(r"(?<=[?&])(code|state|token)=[^&\s]*", re.IGNORECASE)

def redact_query(path: str) -> str:

    return SECRET_QUERY.sub(lambda match: f"{match.group(1)}=[hidden]", path)

class RedactQueryFilter(logging.Filter):
    """ Hide sign-in codes in uvicorn's access log lines """

    def filter(self, record: logging.LogRecord) -> bool:

        # Access log arguments are (client, method, path, http version, status)
        if isinstance(record.args, tuple) and len(record.args) >= 3:
            record.args = (*record.args[:2], redact_query(str(record.args[2])), *record.args[3:])

        return True

def configure_logging() -> None:

    logging.getLogger("uvicorn.access").addFilter(RedactQueryFilter())

    # Show the app's own warnings, such as blocked sign-ins, with time and level
    logger = logging.getLogger("app")

    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
