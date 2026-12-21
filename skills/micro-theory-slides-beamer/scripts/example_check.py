#!/usr/bin/env python3
"""Recompute every number the running example puts on a frame, with exact fractions.

Name this script in the SRC line of each frame that shows its numbers, and replace the body for each paper.
The body below is the template's example: a market for used cars with hidden quality (Akerlof, 1970) and
optional certification at a cost.
"""
from fractions import Fraction as F

BUYER = {"good": F(10), "bad": F(4)}                          # what a car is worth to a buyer
OWNERS = {"keen": ("good", F(8), F(1, 4)),                    # type: (quality, owner's value, population share)
          "ready": ("good", F(5), F(1, 4)),
          "bad": ("bad", F(2), F(1, 2))}


def pool_price(sellers):
    """Competitive buyers pay the average buyer value of the cars offered."""
    mass = sum(OWNERS[s][2] for s in sellers)
    return sum(OWNERS[s][2] * BUYER[OWNERS[s][0]] for s in sellers) / mass


def no_certification():
    """Highest-price equilibrium without certification: start with every car offered, drop owners who refuse."""
    offered = set(OWNERS)
    while True:
        p = pool_price(offered)
        keep = {s for s in offered if OWNERS[s][1] <= p}
        if keep == offered:
            return p, offered
        offered = keep


def surplus(traded, certified, k):
    """Total surplus per car on the road, and each owner group's share; buyers pay their expected value."""
    gains = sum(OWNERS[s][2] * (BUYER[OWNERS[s][0]] - OWNERS[s][1]) for s in traded)
    cost = sum(OWNERS[s][2] * k for s in certified)
    return gains, cost, gains - cost


# frame 4: if every car were offered
print("all cars offered: price", pool_price(set(OWNERS)), "< keen owner's value", OWNERS["keen"][1])
# frame 5: who stays, the posterior, the price
p, offered = no_certification()
share_good = sum(OWNERS[s][2] for s in offered if OWNERS[s][0] == "good") / sum(OWNERS[s][2] for s in offered)
print("no certification: offered", sorted(offered), "Pr(good | offered) =", share_good, "price =", p)
g0, c0, s0 = surplus(offered, set(), 0)
print(f"   gains {g0}, certification costs {c0}, total surplus {s0}; owners: ready {OWNERS['ready'][2] * (p - OWNERS['ready'][1])}, "
      f"bad {OWNERS['bad'][2] * (p - OWNERS['bad'][1])}")
# frame 6: a keen owner certifies iff 10 - k >= 8
print("certification threshold for keen owners: k* =", BUYER["good"] - OWNERS["keen"][1])
for k in (F(3), F(3, 2), F(1)):
    cert = {s for s in ("keen", "ready") if BUYER["good"] - k >= OWNERS[s][1]}
    traded = cert | {"bad"}                                    # uncertified pool is lemons only, price 4 >= 2
    g, c, s = surplus(traded, cert, k)
    shares = {s_: OWNERS[s_][2] * ((BUYER["good"] - k) if s_ in cert else BUYER["bad"]) - OWNERS[s_][2] * OWNERS[s_][1]
              for s_ in traded}
    print(f"k = {k}: certify {sorted(cert)}, gains {g}, certification costs {c}, total surplus {s}, owners {{{', '.join(f'{a}: {b}' for a, b in sorted(shares.items()))}}}")
# expected: price 7 if all offered; posterior 1/3, price 6; surplus 9/4 without certification;
# k = 3: ready certify, costs 3/4, total 3/2 (ready 1/2, bad 1); k = 3/2 and k = 1: everyone good certifies, total 2 and 9/4
