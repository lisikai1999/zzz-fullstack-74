from collections import defaultdict
from sqlalchemy.orm import Session
from app.models.match import Match
from app.models.season import Season
from app.models.standing import Standing


def compute_standings(db: Session, season_id: int) -> list[Standing]:
    """Compute and persist standings from played matches."""
    season = db.query(Season).get(season_id)
    if not season:
        raise ValueError("Season not found")

    matches = db.query(Match).filter(
        Match.season_id == season_id,
        Match.status == "played"
    ).all()

    stats: dict[int, dict] = defaultdict(lambda: {
        "played": 0, "won": 0, "drawn": 0, "lost": 0,
        "goals_for": 0, "goals_against": 0, "away_goals": 0,
    })

    for m in matches:
        h = stats[m.home_team_id]
        a = stats[m.away_team_id]
        h["played"] += 1
        a["played"] += 1
        h["goals_for"] += m.home_score
        h["goals_against"] += m.away_score
        a["goals_for"] += m.away_score
        a["goals_against"] += m.home_score
        a["away_goals"] += m.away_score

        if m.home_score > m.away_score:
            h["won"] += 1
            a["lost"] += 1
        elif m.home_score < m.away_score:
            a["won"] += 1
            h["lost"] += 1
        else:
            h["drawn"] += 1
            a["drawn"] += 1

    # Compute total points for each team
    team_points: dict[int, int] = {}
    for team_id, s in stats.items():
        team_points[team_id] = (
            s["won"] * season.win_points + s["drawn"] * season.draw_points + s["lost"] * season.loss_points
        )

    # Group teams by points to identify tied groups
    points_groups: dict[int, set[int]] = defaultdict(set)
    for team_id, pts in team_points.items():
        points_groups[pts].add(team_id)

    # Head-to-head: only matches between teams with the same total points
    h2h_points = _compute_head_to_head(matches, season, points_groups)

    # Build sortable list
    tiebreakers = season.tiebreaker_order.split(",")
    team_list = []
    for team_id, s in stats.items():
        points = team_points[team_id]
        gd = s["goals_for"] - s["goals_against"]
        sort_key = _build_sort_key(points, gd, s["away_goals"], h2h_points.get(team_id, 0), tiebreakers)
        team_list.append((team_id, s, points, gd, sort_key))

    team_list.sort(key=lambda x: x[4], reverse=True)

    # Persist standings
    db.query(Standing).filter(Standing.season_id == season_id).delete()
    standings = []
    for pos, (team_id, s, points, gd, _) in enumerate(team_list, 1):
        standing = Standing(
            season_id=season_id,
            team_id=team_id,
            played=s["played"],
            won=s["won"],
            drawn=s["drawn"],
            lost=s["lost"],
            goals_for=s["goals_for"],
            goals_against=s["goals_against"],
            goal_difference=gd,
            points=points,
            position=pos,
        )
        db.add(standing)
        standings.append(standing)

    db.commit()
    return standings


def _build_sort_key(points: int, gd: int, away_goals: int, h2h: int, tiebreakers: list[str]) -> tuple:
    key = [points]
    for tb in tiebreakers:
        if tb == "goal_difference":
            key.append(gd)
        elif tb == "head_to_head":
            key.append(h2h)
        elif tb == "away_goals":
            key.append(away_goals)
    return tuple(key)


def _compute_head_to_head(
    matches: list[Match], season: Season, points_groups: dict[int, set[int]]
) -> dict[int, int]:
    """
    Compute head-to-head points only from matches between teams that share
    the same total points (i.e. tied teams). Matches involving teams from
    different points tiers are excluded.
    """
    # Build a set of tied-team pairs for fast lookup
    tied_pairs: set[frozenset[int]] = set()
    for pts, group in points_groups.items():
        if len(group) >= 2:
            for t in group:
                for u in group:
                    if t < u:
                        tied_pairs.add(frozenset((t, u)))

    h2h: dict[int, int] = defaultdict(int)
    for m in matches:
        pair = frozenset((m.home_team_id, m.away_team_id))
        if pair not in tied_pairs:
            continue
        if m.home_score > m.away_score:
            h2h[m.home_team_id] += season.win_points
        elif m.home_score < m.away_score:
            h2h[m.away_team_id] += season.win_points
        else:
            h2h[m.home_team_id] += season.draw_points
            h2h[m.away_team_id] += season.draw_points
    return h2h
