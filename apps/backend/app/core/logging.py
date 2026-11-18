import logging
import re

SECRET_QUERY = re.compile(r"(?<=[?&])(code|state|token)=[^&\s]*", re.IGNORECASE)

def redact_query(path: str) -> str:

    return SECRET_QUERY.sub(lambda match: f"{match.group(1)}=[hidden]", path)

class RedactQueryFilter(logging.Filter):

    def filter(self, record: logging.LogRecord) -> bool:

        if isinstance(record.args, tuple) and len(record.args) >= 3:
            record.args = (
                *record.args[:2], 
                redact_query(str(record.args[2])), 
                *record.args[3:]
            )

        return True

def configure_logging() -> None:

    logging.getLogger("uvicorn.access").addFilter(RedactQueryFilter())
    logger = logging.getLogger("app")

    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
