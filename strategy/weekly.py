"""One close at a time. Scores must be comparable, higher is better."""
from math import isfinite
from validation.weekly import local_day


class WeeklySelector:
    def __init__(self, floor, premium=0., adaptive=True):
        if not isfinite(floor) or not isfinite(premium) or premium < 0:
            raise ValueError("Invalid threshold")
        self.floor, self.premium, self.adaptive = floor, premium, adaptive
        self.days = []
        self.used = set()

    def close(self, session, candidates, held):
        """Pass None for missing coverage, [] for a valid but empty scan."""
        day = local_day(session)
        if self.days and day <= self.days[-1]["day"]:
            raise ValueError("Sessions must be strictly increasing")
        week = day.to_period("W-SUN")
        used = self.used if self.days and week == self.days[-1]["week"] else set()
        scores = {}
        for symbol, score in ([] if candidates is None else candidates):
            tk = symbol.strip().upper()
            if not tk or not isfinite(score):
                raise ValueError("Invalid candidate")
            scores[tk] = max(score,scores.get(tk,score))
        blocked = used | {s.strip().upper() for s in held}
        chosen = []
        for tk in sorted(scores, key=lambda x:(-scores[x],x)):
            if tk in blocked:
                continue
            n = len(used)+len(chosen)
            if self.adaptive and n>=3:
                break
            threshold = self.floor + (self.premium if self.adaptive and n==2 else 0)
            if scores[tk]<threshold:
                break
            chosen.append(tk)
        reason = ("missing" if candidates is None else "empty" if not scores else
                  "held_or_duplicate" if set(scores)<=blocked else "weekly_limit" if self.adaptive and len(used)>=3
                  else "selected" if chosen else "below_threshold")
        self.days.append(dict(day=day,week=week,picks=tuple(chosen),reason=reason))
        self.used = used.union(chosen)
        return chosen

    def empty_weeks(self):
        groups = {}
        for row in self.days:
            groups.setdefault(str(row["week"]),set()).add(row["reason"])
        return {k:sorted(v) for k,v in groups.items() if "selected" not in v}
