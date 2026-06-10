export interface Team {
  id: number
  name: string
  city: string
  venue_id: number
  venue?: Venue
}

export interface Venue {
  id: number
  name: string
  city: string
  max_matches_per_day: number
}

export interface Season {
  id: number
  name: string
  start_date: string
  end_date: string
  win_points: number
  draw_points: number
  loss_points: number
  tiebreaker_order: string
  rest_days: string
  max_matches_per_round: number
  status: string
}

export interface Match {
  id: number
  season_id: number
  round: number
  match_date: string | null
  home_team_id: number
  away_team_id: number
  venue_id: number
  home_score: number | null
  away_score: number | null
  status: string
  leg: number
  home_team?: Team
  away_team?: Team
}

export interface Standing {
  team_id: number
  team?: Team
  played: number
  won: number
  drawn: number
  lost: number
  goals_for: number
  goals_against: number
  goal_difference: number
  points: number
  position: number
}

export interface KnockoutMatch {
  id: number
  season_id: number
  stage: 'QF' | 'SF' | 'F'
  match_number: number
  leg: number
  home_team_id: number | null
  away_team_id: number | null
  home_score: number | null
  away_score: number | null
  match_date: string | null
  winner_team_id: number | null
  home_team?: Team | null
  away_team?: Team | null
}

export interface Violation {
  constraint: string
  description: string
  priority?: number
}

export interface FairnessReport {
  per_team: Record<number, { mean_gap: number; std_gap: number; min_gap: number; max_gap: number }>
  overall_fairness_score: number
}
