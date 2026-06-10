import json
from datetime import timedelta
from sqlalchemy.orm import Session
from app.models.team import Team
from app.models.season import Season
from app.models.match import Match
from app.services.berger import generate_berger_schedule, MatchSlot
from app.services.constraints import ConstraintEngine


def generate_season_schedule(db: Session, season_id: int, team_ids: list[int]) -> list[Match]:
    """Generate full schedule for a season: Berger table + constraint satisfaction."""
    season = db.query(Season).get(season_id)
    if not season:
        raise ValueError("Season not found")

    teams = db.query(Team).filter(Team.id.in_(team_ids)).all()
    if len(teams) < 2:
        raise ValueError("Need at least 2 teams")

    team_venues = {t.id: t.venue_id for t in teams}
    team_dicts = [{"id": t.id, "city": t.city, "venue_id": t.venue_id} for t in teams]

    # Generate base schedule with Berger table
    slots = generate_berger_schedule(team_ids, team_venues)

    # Apply constraint satisfaction
    rest_days = json.loads(season.rest_days) if season.rest_days else []
    engine = ConstraintEngine(team_dicts, rest_days, season.max_matches_per_round)
    slots = engine.satisfy(slots)

    # Assign dates per round: compute each round's date first, then assign to all matches in that round.
    # If a round date lands on a rest day, the entire round shifts forward until a valid date.
    total_rounds = max(s.round for s in slots) if slots else 0
    start = season.start_date
    end = season.end_date
    days_available = (end - start).days
    if total_rounds > 0:
        interval = max(1, days_available // total_rounds)
    else:
        interval = 7

    rest_day_set = set(rest_days)

    # Pre-compute date for each round, skipping rest days for the whole round
    round_dates: dict[int, object] = {}
    next_date = start
    for r in range(1, total_rounds + 1):
        candidate = start + timedelta(days=(r - 1) * interval)
        # Ensure we never go backward from previous round
        if r > 1 and candidate <= round_dates[r - 1]:
            candidate = round_dates[r - 1] + timedelta(days=1)
        # Skip entire rest days - advance the whole round
        while candidate.isoformat() in rest_day_set:
            candidate += timedelta(days=1)
        round_dates[r] = candidate

    # Delete existing matches for this season
    db.query(Match).filter(Match.season_id == season_id).delete()

    matches = []
    for slot in slots:
        match = Match(
            season_id=season_id,
            round=slot.round,
            match_date=round_dates[slot.round],
            home_team_id=slot.home_team_id,
            away_team_id=slot.away_team_id,
            venue_id=slot.venue_id,
            leg=slot.leg,
        )
        db.add(match)
        matches.append(match)

    season.status = "active"
    db.commit()
    return matches
