import time
from router import route, Breaker
from friday.models import call_big, call_small

print("Testing Live Router...")
b = Breaker()

print("Asking Easy Question...")
r1 = route("hi", call_big, call_small, 5.0, b, time.time, time.sleep)
print("Lane: " + str(r1["lane"]) + " | Fallback: " + str(r1["fallback"]))

print("Asking Hard Question...")
r2 = route("write a python function", call_big,
           call_small, 10.0, b, time.time, time.sleep)
print("Lane: " + str(r2["lane"]) + " | Fallback: " + str(r2["fallback"]))
