import time
import random
from googleapiclient.errors import HttpError
def safe_execute(request, retries=6):
    for attempt in range(retries + 1):
        time.sleep(1)
        try:
            return request.execute()
        except HttpError as error:
            status = error.resp.status
            message = str(error).lower()
            retryable = (
                status in (429, 500, 502, 503, 504)
                or (
                    status == 403
                    and (
                        "ratelimitexceeded" in message
                        or "quota exceeded" in message
                    )
                )
            )
            if not retryable or attempt == retries:
                raise
            delay = min(64, 2 ** (attempt + 1))
            delay += random.random()
            print(
                f"Gmail rate limit. Retrying in {delay:.1f}s",
                flush=True
            )
            time.sleep(delay)
