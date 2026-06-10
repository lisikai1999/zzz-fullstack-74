from sqlalchemy.orm import Session
from app.models.knockout import KnockoutMatch
from app.models.standing import Standing


def generate_knockout_bracket(db: Session, season_id: int) -> list[KnockoutMatch]:
    """Generate knockout bracket from top 8 in standings."""
    standings = db.query(Standing).filter(
        Standing.season_id == season_id
    ).order_by(Standing.position).limit(8).all()

    if len(standings) < 8:
        raise ValueError(f"Need at least 8 teams in standings, got {len(standings)}")

    # Clear existing knockout for this season
    db.query(KnockoutMatch).filter(KnockoutMatch.season_id == season_id).delete()

    # QF pairings: 1v8, 2v7, 3v6, 4v5
    pairings = [(0, 7), (1, 6), (2, 5), (3, 4)]
    bracket = []

    for match_num, (high_idx, low_idx) in enumerate(pairings, 1):
        higher_seed = standings[high_idx].team_id
        lower_seed = standings[low_idx].team_id

        # Leg 1: lower seed at home
        leg1 = KnockoutMatch(
            season_id=season_id, stage="QF", match_number=match_num, leg=1,
            home_team_id=lower_seed, away_team_id=higher_seed,
        )
        # Leg 2: higher seed at home
        leg2 = KnockoutMatch(
            season_id=season_id, stage="QF", match_number=match_num, leg=2,
            home_team_id=higher_seed, away_team_id=lower_seed,
        )
        db.add(leg1)
        db.add(leg2)
        bracket.extend([leg1, leg2])

    # Semi-final placeholders
    for match_num in range(1, 3):
        for leg in (1, 2):
            sf = KnockoutMatch(
                season_id=season_id, stage="SF", match_number=match_num, leg=leg,
            )
            db.add(sf)
            bracket.append(sf)

    # Final placeholders
    for leg in (1, 2):
        f = KnockoutMatch(
            season_id=season_id, stage="F", match_number=1, leg=leg,
        )
        db.add(f)
        bracket.append(f)

    db.commit()
    return bracket


def resolve_knockout_tie(db: Session, season_id: int, stage: str, match_number: int) -> int | None:
    """Determine winner of a two-leg tie using away goals rule."""
    legs = db.query(KnockoutMatch).filter(
        KnockoutMatch.season_id == season_id,
        KnockoutMatch.stage == stage,
        KnockoutMatch.match_number == match_number,
    ).order_by(KnockoutMatch.leg).all()

    if len(legs) != 2 or legs[0].home_score is None or legs[1].home_score is None:
        return None

    leg1, leg2 = legs[0], legs[1]
    # team_a is home in leg1, team_b is away in leg1
    team_a = leg1.home_team_id
    team_b = leg1.away_team_id

    agg_a = leg1.home_score + leg2.away_score
    agg_b = leg1.away_score + leg2.home_score

    if agg_a > agg_b:
        winner = team_a
    elif agg_b > agg_a:
        winner = team_b
    else:
        # Away goals rule
        away_a = leg2.away_score  # team_a's away goals (scored in leg 2 as away)
        away_b = leg1.away_score  # team_b's away goals (scored in leg 1 as away)
        if away_a > away_b:
            winner = team_a
        elif away_b > away_a:
            winner = team_b
        else:
            return None  # needs penalties

    # Store winner
    leg1.winner_team_id = winner
    leg2.winner_team_id = winner

    # Advance winner to next stage
    _advance_winner(db, season_id, stage, match_number, winner)
    db.commit()
    return winner


def _advance_winner(db: Session, season_id: int, stage: str, match_number: int, winner_id: int):
    """Place winner into next stage slot."""
    if stage == "QF":
        next_stage = "SF"
        next_match = (match_number + 1) // 2  # QF1,2 -> SF1; QF3,4 -> SF2
        is_home = (match_number % 2 == 0)
    elif stage == "SF":
        next_stage = "F"
        next_match = 1
        is_home = (match_number == 2)
    else:
        return

    next_legs = db.query(KnockoutMatch).filter(
        KnockoutMatch.season_id == season_id,
        KnockoutMatch.stage == next_stage,
        KnockoutMatch.match_number == next_match,
    ).all()

    for leg in next_legs:
        if is_home:
            leg.home_team_id = winner_id
        else:
            leg.away_team_id = winner_id
