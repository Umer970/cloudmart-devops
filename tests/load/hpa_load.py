import sys
import time
import threading
import urllib.request

URL = "http://product:5001/products"

workers = int(sys.argv[1])
duration = int(sys.argv[2])

lock = threading.Lock()
success = 0
failed = 0
total_latency = 0

deadline = time.monotonic() + duration

def generate_load():
    global success, failed, total_latency

    while time.monotonic() < deadline:
        start = time.monotonic()

        try:
            with urllib.request.urlopen(
                URL, timeout=5
            ) as response:
                response.read()

                if response.status != 200:
                    raise RuntimeError("Unexpected status")

            latency = time.monotonic() - start

            with lock:
                success += 1
                total_latency += latency

        except Exception:
            with lock:
                failed += 1

        time.sleep(0.02)

threads = [
    threading.Thread(target=generate_load)
    for _ in range(workers)
]

start_time = time.monotonic()

print(f"Concurrent workers: {workers}", flush=True)
print(f"Duration: {duration}s", flush=True)

for thread in threads:
    thread.start()

for thread in threads:
    thread.join()

elapsed = time.monotonic() - start_time
total = success + failed

print("\n===== LOAD TEST RESULTS =====")
print(f"Total requests: {total}")
print(f"Successful requests: {success}")
print(f"Failed requests: {failed}")
print(f"Elapsed time: {elapsed:.2f}s")
print(f"Successful requests/sec: {success / elapsed:.2f}")
print(f"Error rate: {failed / max(total, 1) * 100:.2f}%")
print(f"Average successful latency: {total_latency / max(success, 1) * 1000:.2f}ms")
