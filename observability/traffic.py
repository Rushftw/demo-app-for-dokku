"""Pretends to be visitors, so the dashboard has something to show."""

import random
import time
import urllib.error
import urllib.request

# "/" is opened most often, "/error" only sometimes.
PAGES = ["/"] * 5 + ["/hello/Rush"] * 3 + ["/slow", "/error"]

while True:
    page = random.choice(PAGES)
    try:
        with urllib.request.urlopen(f"http://app:8000{page}", timeout=10) as response:
            print(page, response.status)
    except urllib.error.HTTPError as error:
        print(page, error.code)
    except OSError as error:
        print("app is not ready yet:", error)
    time.sleep(random.uniform(0.3, 1.2))
