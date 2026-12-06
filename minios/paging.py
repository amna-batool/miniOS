"""Page replacement algorithms: FIFO, LRU and OPT."""


def fifo(reference_string, capacity):
    if capacity <= 0:
        raise ValueError("Frame capacity must be positive")

    frames = []
    queue = []
    faults = 0
    history = []

    for page in reference_string:
        if page not in frames:
            faults += 1

            if len(frames) >= capacity:
                victim = queue.pop(0)
                frames.remove(victim)

            frames.append(page)
            queue.append(page)

        history.append(list(frames))

    return {
        "algorithm": "FIFO",
        "faults": faults,
        "hits": len(reference_string) - faults,
        "history": history,
    }


def lru(reference_string, capacity):
    if capacity <= 0:
        raise ValueError("Frame capacity must be positive")

    frames = []
    faults = 0
    history = []

    for page in reference_string:
        if page in frames:
            frames.remove(page)
            frames.append(page)
        else:
            faults += 1

            if len(frames) >= capacity:
                frames.pop(0)

            frames.append(page)

        history.append(list(frames))

    return {
        "algorithm": "LRU",
        "faults": faults,
        "hits": len(reference_string) - faults,
        "history": history,
    }


def optimal(reference_string, capacity):
    if capacity <= 0:
        raise ValueError("Frame capacity must be positive")

    frames = []
    faults = 0
    history = []

    for index, page in enumerate(reference_string):
        if page not in frames:
            faults += 1

            if len(frames) >= capacity:
                future = reference_string[index + 1:]

                def next_use(frame):
                    return (
                        future.index(frame)
                        if frame in future
                        else float("inf")
                    )

                victim = max(frames, key=next_use)
                frames.remove(victim)

            frames.append(page)

        history.append(list(frames))

    return {
        "algorithm": "OPT",
        "faults": faults,
        "hits": len(reference_string) - faults,
        "history": history,
    }
