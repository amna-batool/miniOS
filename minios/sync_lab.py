
"""sync_lab.py - M2 synchronization demonstrations.

Lecture 8 and 9: semaphores, mutexes, race conditions,
and deadlock prevention.
"""

import threading
from collections import deque


def run_bounded_buffer():
    """Demonstrate producer-consumer synchronization."""

    capacity = 5
    buffer = deque()

    empty = threading.Semaphore(capacity)
    full = threading.Semaphore(0)
    mutex = threading.Lock()

    total_items = 10
    events = []
    errors = []

    def producer(producer_id):
        # Lecture concept: empty/full semaphores and mutex protect
        # the bounded shared buffer from overflow.
        for number in range(5):
            item = f"P{producer_id}-Item{number + 1}"

            empty.acquire()
            with mutex:
                buffer.append(item)
                events.append(f"Producer {producer_id} produced {item}")
                print(events[-1])
            full.release()

    def consumer(consumer_id):
        # Lecture concept: consumers wait on the full semaphore
        # before removing an item from the shared buffer.
        while True:
            full.acquire()
            with mutex:
                item = buffer.popleft()
                if item is None:
                    events.append(f"Consumer {consumer_id} stopped")
                    print(events[-1])
                    empty.release()
                    return

                events.append(f"Consumer {consumer_id} consumed {item}")
                print(events[-1])
            empty.release()

    producers = [
        threading.Thread(target=producer, args=(i,))
        for i in range(1, 3)
    ]

    consumers = [
        threading.Thread(target=consumer, args=(i,))
        for i in range(1, 3)
    ]

    for thread in consumers + producers:
        thread.start()

    for thread in producers:
        thread.join(timeout=5)
        if thread.is_alive():
            errors.append("Producer thread timed out")

    if not errors:
        # Sentinel values tell consumers that production is finished.
        for _ in consumers:
            empty.acquire()
            with mutex:
                buffer.append(None)
            full.release()

    for thread in consumers:
        thread.join(timeout=5)
        if thread.is_alive():
            errors.append("Consumer thread timed out")

    produced = sum(" produced " in event for event in events)
    consumed = sum(" consumed " in event for event in events)

    print("\nBounded Buffer Summary")
    print(f"Capacity: {capacity}")
    print(f"Produced: {produced}")
    print(f"Consumed: {consumed}")
    print(f"Remaining items: {len(buffer)}")

    if errors:
        raise RuntimeError("; ".join(errors))

    return {
        "capacity": capacity,
        "produced": produced,
        "consumed": consumed,
        "remaining": len(buffer),
        "events": events,
    }


def run_race():
    """Demonstrate an unlocked race and a locked counter."""

    increments = 1_000_000
    expected = increments * 2

    unlocked_counter = [0]
    first_increment = threading.Barrier(2)

    def unsafe_worker():
        # Lecture concept: both threads read the same shared value
        # before either writes it, deliberately exposing lost updates.
        old_value = unlocked_counter[0]
        first_increment.wait()
        unlocked_counter[0] = old_value + 1

        for _ in range(increments - 1):
            unlocked_counter[0] += 1

    threads = [
        threading.Thread(target=unsafe_worker)
        for _ in range(2)
    ]

    for thread in threads:
        thread.start()

    for thread in threads:
        thread.join(timeout=30)

    if any(thread.is_alive() for thread in threads):
        raise RuntimeError("Unlocked counter threads timed out")

    unlocked_result = unlocked_counter[0]
    lost_updates = expected - unlocked_result

    print("Race Condition - Without Lock")
    print(f"Expected counter: {expected}")
    print(f"Actual counter: {unlocked_result}")
    print(f"Lost updates: {lost_updates}")

    locked_counter = [0]
    mutex = threading.Lock()

    def safe_worker():
        # Lecture concept: mutex provides mutual exclusion
        # while updating the shared counter.
        for _ in range(increments):
            with mutex:
                locked_counter[0] += 1

    threads = [
        threading.Thread(target=safe_worker)
        for _ in range(2)
    ]

    for thread in threads:
        thread.start()

    for thread in threads:
        thread.join(timeout=30)

    if any(thread.is_alive() for thread in threads):
        raise RuntimeError("Locked counter threads timed out")

    locked_result = locked_counter[0]

    print("\nRace Condition - With Lock")
    print(f"Expected counter: {expected}")
    print(f"Actual counter: {locked_result}")
    print(f"Lost updates: {expected - locked_result}")

    return {
        "expected": expected,
        "unlocked": unlocked_result,
        "lost_updates": lost_updates,
        "locked": locked_result,
    }


def run_philosophers():
    """Demonstrate deadlock-free dining philosophers."""

    count = 5

    forks = [threading.Lock() for _ in range(count)]

    # Lecture concept: allowing at most four philosophers to compete
    # prevents circular waiting and therefore prevents deadlock.
    waiter = threading.Semaphore(count - 1)

    events = []
    event_lock = threading.Lock()
    errors = []

    def log(message):
        with event_lock:
            events.append(message)
            print(message)

    def philosopher(number):
        left = number
        right = (number + 1) % count

        log(f"Philosopher {number + 1} is thinking")
        log(f"Philosopher {number + 1} is waiting")

        waiter.acquire()
        try:
            forks[left].acquire()
            try:
                forks[right].acquire()
                try:
                    log(f"Philosopher {number + 1} is eating")
                finally:
                    forks[right].release()
            finally:
                forks[left].release()
        finally:
            waiter.release()

        log(f"Philosopher {number + 1} finished eating")

    threads = [
        threading.Thread(target=philosopher, args=(i,))
        for i in range(count)
    ]

    for thread in threads:
        thread.start()

    for thread in threads:
        thread.join(timeout=10)
        if thread.is_alive():
            errors.append("Philosopher thread timed out")

    if errors:
        raise RuntimeError("; ".join(errors))

    eaten = sum(" is eating" in event for event in events)

    print("\nDining Philosophers Summary")
    print(f"Philosophers: {count}")
    print(f"Forks: {count}")
    print(f"Philosophers who ate: {eaten}")

    return {
        "philosophers": count,
        "forks": count,
        "eaten": eaten,
        "events": events,
    }
