import json
import random
from dataclasses import dataclass
from collections import Counter, defaultdict
from app.services.berger import MatchSlot


@dataclass
class Violation:
    constraint: str
    match_index: int
    description: str
    priority: int


class ConstraintEngine:
    def __init__(self, teams: list[dict], season_rest_days: list[str], max_matches_per_round: int):
        """
        teams: list of dicts with keys id, city, venue_id
        season_rest_days: ISO date strings of rest days
        max_matches_per_round: max simultaneous matches per round
        """
        self.teams = {t["id"]: t for t in teams}
        self.rest_days = set(season_rest_days)
        self.max_matches_per_round = max_matches_per_round
        self.city_groups = self._build_city_groups(teams)

    def _build_city_groups(self, teams: list[dict]) -> dict[str, set[int]]:
        groups: dict[str, set[int]] = defaultdict(set)
        for t in teams:
            groups[t["city"]].add(t["id"])
        return {city: ids for city, ids in groups.items() if len(ids) >= 2}

    def find_violations(self, schedule: list[MatchSlot]) -> list[Violation]:
        violations = []
        violations.extend(self._check_venue_capacity(schedule))
        violations.extend(self._check_consecutive_home_away(schedule))
        violations.extend(self._check_derby_spread(schedule))
        return violations

    def _check_venue_capacity(self, schedule: list[MatchSlot]) -> list[Violation]:
        violations = []
        by_round: dict[int, list[int]] = defaultdict(list)
        for i, m in enumerate(schedule):
            by_round[m.round].append(i)

        for round_num, indices in by_round.items():
            venue_counts: Counter = Counter()
            for idx in indices:
                venue_counts[schedule[idx].venue_id] += 1
            total_in_round = len(indices)
            if total_in_round > self.max_matches_per_round:
                violations.append(Violation(
                    constraint="venue_capacity",
                    match_index=indices[-1],
                    description=f"Round {round_num} has {total_in_round} matches (max {self.max_matches_per_round})",
                    priority=1,
                ))
        return violations

    def _check_consecutive_home_away(self, schedule: list[MatchSlot]) -> list[Violation]:
        violations = []
        team_rounds: dict[int, list[tuple[int, str]]] = defaultdict(list)
        for i, m in enumerate(schedule):
            team_rounds[m.home_team_id].append((m.round, "H"))
            team_rounds[m.away_team_id].append((m.round, "A"))

        for team_id, entries in team_rounds.items():
            entries.sort(key=lambda x: x[0])
            consec_h = 0
            consec_a = 0
            for round_num, ha in entries:
                if ha == "H":
                    consec_h += 1
                    consec_a = 0
                else:
                    consec_a += 1
                    consec_h = 0
                if consec_h > 2:
                    violations.append(Violation(
                        constraint="consecutive_home_away",
                        match_index=-1,
                        description=f"Team {team_id} has {consec_h} consecutive home in round {round_num}",
                        priority=2,
                    ))
                if consec_a > 2:
                    violations.append(Violation(
                        constraint="consecutive_home_away",
                        match_index=-1,
                        description=f"Team {team_id} has {consec_a} consecutive away in round {round_num}",
                        priority=2,
                    ))
        return violations

    def _check_derby_spread(self, schedule: list[MatchSlot]) -> list[Violation]:
        violations = []
        for city, team_ids in self.city_groups.items():
            derby_rounds = []
            for i, m in enumerate(schedule):
                if m.home_team_id in team_ids and m.away_team_id in team_ids:
                    derby_rounds.append((m.round, i))
            derby_rounds.sort()
            for j in range(1, len(derby_rounds)):
                if derby_rounds[j][0] - derby_rounds[j - 1][0] <= 1:
                    violations.append(Violation(
                        constraint="derby_spread",
                        match_index=derby_rounds[j][1],
                        description=f"Derby in {city}: rounds {derby_rounds[j-1][0]} and {derby_rounds[j][0]} too close",
                        priority=3,
                    ))
        return violations

    def satisfy(self, schedule: list[MatchSlot], max_iterations: int = 5000) -> list[MatchSlot]:
        """Try to resolve violations via local search (round swaps).
        Each swap is only accepted if total violation count strictly decreases."""
        best_count = len(self.find_violations(schedule))
        stale = 0

        for _ in range(max_iterations):
            if best_count == 0:
                break

            violations = self.find_violations(schedule)
            violations.sort(key=lambda v: v.priority)

            fixed = False
            # Try highest-priority first, then random
            candidates = [violations[0]]
            if len(violations) > 1:
                candidates.append(random.choice(violations))

            for violation in candidates:
                if self._try_fix(schedule, violation, best_count):
                    best_count = len(self.find_violations(schedule))
                    fixed = True
                    stale = 0
                    break

            if not fixed:
                stale += 1
                if stale > 200:
                    break

        return schedule

    def _try_fix(self, schedule: list[MatchSlot], violation: Violation, current_count: int) -> bool:
        """Dispatch to specific fix, only accept if violations decrease."""
        if violation.constraint == "consecutive_home_away":
            return self._fix_consecutive(schedule, violation, current_count)
        elif violation.constraint == "derby_spread":
            return self._fix_derby(schedule, violation, current_count)
        elif violation.constraint == "venue_capacity":
            return self._fix_capacity(schedule, violation, current_count)
        return False

    def _swap_rounds(self, schedule: list[MatchSlot], idx_a: int, idx_b: int):
        """Swap the round assignments of two matches."""
        round_a = schedule[idx_a].round
        round_b = schedule[idx_b].round
        ma = schedule[idx_a]
        mb = schedule[idx_b]
        schedule[idx_a] = MatchSlot(round_b, ma.home_team_id, ma.away_team_id, ma.venue_id, ma.leg)
        schedule[idx_b] = MatchSlot(round_a, mb.home_team_id, mb.away_team_id, mb.venue_id, mb.leg)

    def _try_swap_and_check(self, schedule: list[MatchSlot], idx_a: int, idx_b: int, current_count: int) -> bool:
        """Swap two matches' rounds, accept only if violations decrease, otherwise revert."""
        self._swap_rounds(schedule, idx_a, idx_b)
        new_count = len(self.find_violations(schedule))
        if new_count < current_count:
            return True
        # Revert
        self._swap_rounds(schedule, idx_a, idx_b)
        return False

    def _fix_consecutive(self, schedule: list[MatchSlot], violation: Violation, current_count: int) -> bool:
        parts = violation.description.split()
        team_id = int(parts[1])

        team_matches = [(i, m) for i, m in enumerate(schedule)
                        if m.home_team_id == team_id or m.away_team_id == team_id]
        team_matches.sort(key=lambda x: x[1].round)

        # Try swapping each of this team's matches with a match from a different round
        random.shuffle(team_matches)
        for idx, match in team_matches:
            other_candidates = [
                (j, m) for j, m in enumerate(schedule)
                if m.round != match.round
                and j != idx
                and m.home_team_id != team_id
                and m.away_team_id != team_id
            ]
            if not other_candidates:
                continue

            random.shuffle(other_candidates)
            for t_idx, _ in other_candidates[:5]:
                if self._try_swap_and_check(schedule, idx, t_idx, current_count):
                    return True

        return False

    def _fix_derby(self, schedule: list[MatchSlot], violation: Violation, current_count: int) -> bool:
        if violation.match_index < 0:
            return False
        idx = violation.match_index
        match = schedule[idx]
        current_round = match.round

        # Try swapping with matches in distant rounds
        all_rounds = sorted(set(m.round for m in schedule))
        distant_rounds = [r for r in all_rounds if abs(r - current_round) > 2]
        random.shuffle(distant_rounds)

        for target_round in distant_rounds[:8]:
            targets = [(i, m) for i, m in enumerate(schedule)
                       if m.round == target_round
                       and m.home_team_id != match.home_team_id
                       and m.away_team_id != match.away_team_id
                       and m.home_team_id != match.away_team_id
                       and m.away_team_id != match.home_team_id]
            if not targets:
                continue
            random.shuffle(targets)
            for t_idx, _ in targets[:3]:
                if self._try_swap_and_check(schedule, idx, t_idx, current_count):
                    return True

        return False

    def _fix_capacity(self, schedule: list[MatchSlot], violation: Violation, current_count: int) -> bool:
        idx = violation.match_index
        if idx < 0:
            return False
        match = schedule[idx]

        # Find rounds that have room
        round_counts: dict[int, int] = defaultdict(int)
        for m in schedule:
            round_counts[m.round] += 1

        under_cap_rounds = [r for r, c in round_counts.items()
                            if c < self.max_matches_per_round and r != match.round]
        random.shuffle(under_cap_rounds)

        for target_round in under_cap_rounds[:5]:
            # Find a match in target round to swap with
            targets = [(i, m) for i, m in enumerate(schedule) if m.round == target_round]
            if not targets:
                continue
            # Try direct move: swap with any match in target round
            t_idx, _ = random.choice(targets)
            if self._try_swap_and_check(schedule, idx, t_idx, current_count):
                return True

        return False
