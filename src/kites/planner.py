"""How many people a message test needs, and how much of a winner's lead is real.

The page repeats these formulas in JavaScript. tests/test_outputs.py pins the numbers both must give.
"""

import math

# Average of the largest of m draws from a standard normal distribution.
LARGEST = {2: 0.5642, 3: 0.8463, 4: 1.0294, 5: 1.1630, 6: 1.2672}


def people_each(rate: float, lift: float, noise: float, power: float = 0.8416, clear: float = 1.96) -> int:
    """People per message needed to notice a lift (0.2 = 20% more taps), 8 times in 10."""
    if not (0 < rate < 1 and lift > 0 and rate * (1 + lift) < 1):
        raise ValueError("the rate must be between 0 and 1, and the lift above 0")
    b = rate * (1 + lift)
    return math.ceil(noise**2 * (clear + power) ** 2 * (rate * (1 - rate) + b * (1 - b)) / (b - rate) ** 2)


def expect(people: int, messages: int, rate: float, spread: float, noise: float) -> dict:
    """Share people equally between messages and keep the one with the most taps. What does it promise, and what will it deliver?

    Messages differ by "spread" (on a log scale). Each measured rate also carries noise. The winner is picked on the sum of both, so it looks better than it is.
    """
    if messages not in LARGEST or people < messages or not 0 < rate < 1:
        raise ValueError("use 2 to 6 messages, at least one person each, and a rate between 0 and 1")
    error = noise**2 * (1 - rate) / (people / messages * rate)
    total = math.sqrt(spread**2 + error)
    return {"promised": 100 * math.expm1(LARGEST[messages] * total), "delivered": 100 * math.expm1(LARGEST[messages] * spread**2 / total), "real_share": 100 * spread**2 / total**2}

