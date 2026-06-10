from dataclasses import dataclass


@dataclass
class MatchSlot:
    round: int
    home_team_id: int
    away_team_id: int
    venue_id: int
    leg: int


def generate_berger_schedule(team_ids: list[int], team_venues: dict[int, int]) -> list[MatchSlot]:
    """
    Generate double round-robin schedule using Berger table (rotation method).
    Fix position 0, rotate positions 1..n-1 clockwise each round.
    Each round pairs: pos[0] vs pos[n-1], pos[1] vs pos[n-2], etc.
    """
    n = len(team_ids)
    if n < 2:
        return []

    teams = list(team_ids)
    bye = -1
    if n % 2 == 1:
        teams.append(bye)
        n += 1

    num_rounds = n - 1
    matches: list[MatchSlot] = []

    # positions[0] is fixed, positions[1..n-1] rotate
    positions = list(range(n))

    for round_num in range(num_rounds):
        round_matches: list[tuple[int, int]] = []

        for i in range(n // 2):
            home_pos = positions[i]
            away_pos = positions[n - 1 - i]
            # Alternate home/away for the fixed position to balance
            if i == 0 and round_num % 2 == 1:
                home_pos, away_pos = away_pos, home_pos
            round_matches.append((home_pos, away_pos))

        for home_pos, away_pos in round_matches:
            home_id = teams[home_pos]
            away_id = teams[away_pos]
            if home_id == bye or away_id == bye:
                continue
            matches.append(MatchSlot(
                round=round_num + 1,
                home_team_id=home_id,
                away_team_id=away_id,
                venue_id=team_venues[home_id],
                leg=1,
            ))

        # Rotate positions[1..n-1] clockwise: last element goes to position 1
        positions = [positions[0]] + [positions[-1]] + positions[1:-1]

    # Second half: reverse home/away, offset rounds
    second_half: list[MatchSlot] = []
    for m in matches:
        second_half.append(MatchSlot(
            round=m.round + num_rounds,
            home_team_id=m.away_team_id,
            away_team_id=m.home_team_id,
            venue_id=team_venues[m.away_team_id],
            leg=2,
        ))

    return matches + second_half
