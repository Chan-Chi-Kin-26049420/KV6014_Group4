from datetime import date, timedelta

# Past meal dates are rejected, so tests plan meals relative to the day they run
TODAY = date.today()

def day(offset: int = 0) -> str:

    return (TODAY + timedelta(days = offset)).isoformat()
