from typing import Dict, Tuple

DENOMINATIONS = [500, 50, 20, 10, 5, 2, 1]

def make_change(amount: int, available: Dict[int,int]) -> Tuple[Dict[int,int], int]:
    """
    Greedy algorithm: returns denominations to give as change and leftover (if cannot supply exact change).
    amount: integer rupee amount to return
    available: dict {denom: count_available}
    """
    change = {}
    remaining = amount
    for d in DENOMINATIONS:
        if remaining <= 0:
            change[d] = 0
            continue
        use = min(remaining // d, available.get(d, 0))
        change[d] = int(use)
        remaining -= use * d
    return change, remaining

