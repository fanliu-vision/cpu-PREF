import math
import os
import time
from multiprocessing import Process


def hot_loop():
    x = 0.0
    while True:
        for i in range(1, 20000):
            x += math.sqrt(i) * math.sin(i)
        if x > 1e12:
            x = 0.0


def busy_hash():
    data = "cpu-profiler-skill" * 1000
    while True:
        h = 0
        for ch in data:
            h = (h * 131 + ord(ch)) % 1000000007


def main():
    workers = []
    for target in (hot_loop, busy_hash):
        p = Process(target=target)
        p.start()
        workers.append(p)

    print(f"cpu_burn started. parent pid={os.getpid()}")
    for p in workers:
        print(f"worker pid={p.pid}")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        for p in workers:
            p.terminate()
        for p in workers:
            p.join()


if __name__ == "__main__":
    main()