
from mysha.sha256 import sha256


def merkle_root(records):
    if not records:
        return sha256("")

    level = [sha256(r) for r in records]

    while len(level) > 1:
        if len(level) % 2 == 1:
            level.append(level[-1])

        next_level = []

        for i in range(0, len(level), 2):
            combined = level[i] + level[i + 1]
            next_level.append(sha256(combined))

        level = next_level

    return level[0]
