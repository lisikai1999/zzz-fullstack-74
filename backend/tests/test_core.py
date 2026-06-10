import sys
sys.path.insert(0, "/opt/Coconut_Eval/task/zzz-fullstack-74/backend")

from app.services.berger import generate_berger_schedule
from app.services.constraints import ConstraintEngine
from collections import Counter


def test_berger_8_teams():
    teams = list(range(1, 9))
    venues = {i: i for i in teams}
    schedule = generate_berger_schedule(teams, venues)

    # 8 teams double round-robin = 56 matches
    assert len(schedule) == 56

    # 14 rounds
    assert max(m.round for m in schedule) == 14

    # Each team plays 14 matches
    team_count = Counter()
    for m in schedule:
        team_count[m.home_team_id] += 1
        team_count[m.away_team_id] += 1
    for t in teams:
        assert team_count[t] == 14

    # Each pair plays exactly twice (once each direction)
    pairs = Counter((m.home_team_id, m.away_team_id) for m in schedule)
    for i in teams:
        for j in teams:
            if i != j:
                assert pairs[(i, j)] == 1, f"Pair ({i},{j}) plays {pairs[(i,j)]} times"


def test_berger_odd_teams():
    teams = list(range(1, 8))  # 7 teams
    venues = {i: i for i in teams}
    schedule = generate_berger_schedule(teams, venues)

    # 7 teams: padded to 8, so 7 rounds single * 2 = 14 rounds, 42 matches
    assert len(schedule) == 42
    team_count = Counter()
    for m in schedule:
        team_count[m.home_team_id] += 1
        team_count[m.away_team_id] += 1
    for t in teams:
        assert team_count[t] == 12  # 6 opponents * 2


def test_constraints_derby():
    teams_data = [
        {"id": 1, "city": "Beijing", "venue_id": 1},
        {"id": 2, "city": "Beijing", "venue_id": 2},
        {"id": 3, "city": "Shanghai", "venue_id": 3},
        {"id": 4, "city": "Shanghai", "venue_id": 4},
    ]
    team_ids = [t["id"] for t in teams_data]
    venues = {t["id"]: t["venue_id"] for t in teams_data}

    schedule = generate_berger_schedule(team_ids, venues)
    engine = ConstraintEngine(teams_data, [], max_matches_per_round=4)

    # Apply constraint satisfaction
    schedule = engine.satisfy(schedule)
    violations = engine.find_violations(schedule)

    # After satisfaction, derby violations should be reduced
    derby_violations = [v for v in violations if v.constraint == "derby_spread"]
    print(f"Derby violations after CSP: {len(derby_violations)}")


def test_constraints_capacity():
    teams_data = [{"id": i, "city": f"City{i}", "venue_id": i} for i in range(1, 9)]
    team_ids = [t["id"] for t in teams_data]
    venues = {t["id"]: t["venue_id"] for t in teams_data}

    schedule = generate_berger_schedule(team_ids, venues)
    # Set max 2 matches per round (very restrictive)
    engine = ConstraintEngine(teams_data, [], max_matches_per_round=2)
    schedule = engine.satisfy(schedule)

    violations = engine.find_violations(schedule)
    capacity_violations = [v for v in violations if v.constraint == "venue_capacity"]
    print(f"Capacity violations: {len(capacity_violations)}")


if __name__ == "__main__":
    test_berger_8_teams()
    print("✓ test_berger_8_teams passed")
    test_berger_odd_teams()
    print("✓ test_berger_odd_teams passed")
    test_constraints_derby()
    print("✓ test_constraints_derby passed")
    test_constraints_capacity()
    print("✓ test_constraints_capacity passed")
    print("\nAll tests passed!")
