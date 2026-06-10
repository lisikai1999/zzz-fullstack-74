import statistics
from collections import defaultdict
from datetime import date
from sqlalchemy.orm import Session
from app.models.match import Match


def compute_fairness(db: Session, season_id: int) -> dict:
    """Calculate rest day fairness: std deviation of gaps between matches per team."""
    matches = db.query(Match).filter(
        Match.season_id == season_id,
        Match.match_date.isnot(None),
    ).order_by(Match.match_date).all()

    team_dates: dict[int, list[date]] = defaultdict(list)
    for m in matches:
        team_dates[m.home_team_id].append(m.match_date)
        team_dates[m.away_team_id].append(m.match_date)

    per_team = {}
    for team_id, dates in team_dates.items():
        dates.sort()
        gaps = [(dates[i + 1] - dates[i]).days for i in range(len(dates) - 1)]
        if not gaps:
            per_team[team_id] = {"mean_gap": 0, "std_gap": 0, "min_gap": 0, "max_gap": 0}
            continue
        per_team[team_id] = {
            "mean_gap": round(statistics.mean(gaps), 2),
            "std_gap": round(statistics.stdev(gaps), 2) if len(gaps) > 1 else 0,
            "min_gap": min(gaps),
            "max_gap": max(gaps),
        }

    all_stds = [v["std_gap"] for v in per_team.values()]
    overall = round(statistics.stdev(all_stds), 2) if len(all_stds) > 1 else 0

    return {
        "per_team": per_team,
        "overall_fairness_score": overall,
    }
