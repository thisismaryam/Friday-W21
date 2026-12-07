from friday.models import call_big, call_small
from router import route, Breaker
import time
import sys
import os

# Add root folder to path so imports work
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def run():
    print("Testing Live Router...")
    b = Breaker()

    # 1. Easy question
    print("\nAsking Easy Question...")
    r1 = route("hi", call_big, call_small, 5.0, b, time.time, time.sleep)
    print("Lane: " + str(r1["lane"]) + " | Fallback: " + str(r1["fallback"]))

    # 2. Hard question
    print("\nAsking Hard Question...")
    r2 = route("write a python function", call_big,
               call_small, 10.0, b, time.time, time.sleep)
    print("Lane: " + str(r2["lane"]) + " | Fallback: " + str(r2["fallback"]))


if __name__ == "__main__":
    run()
