import api from './index'
import type { Match, Violation } from '../types'

export const generateSchedule = (seasonId: number, teamIds: number[]) =>
  api.post<Match[]>(`/seasons/${seasonId}/generate`, { team_ids: teamIds })

export const getSchedule = (seasonId: number, params?: { round?: number; date?: string }) =>
  api.get<Match[]>(`/seasons/${seasonId}/schedule`, { params })

export const updateScore = (seasonId: number, matchId: number, homeScore: number, awayScore: number) =>
  api.put<Match>(`/seasons/${seasonId}/matches/${matchId}/score`, {
    home_score: homeScore,
    away_score: awayScore,
  })

export const validateMove = (seasonId: number, matchId: number, newRound?: number, newDate?: string) =>
  api.post<{ valid: boolean; violations: Violation[] }>(`/seasons/${seasonId}/validate-move`, {
    match_id: matchId,
    new_round: newRound,
    new_date: newDate,
  })

export const adjustMatch = (seasonId: number, matchId: number, newRound?: number, newDate?: string) =>
  api.post(`/seasons/${seasonId}/adjust`, {
    match_id: matchId,
    new_round: newRound,
    new_date: newDate,
  })

export const getViolations = (seasonId: number) =>
  api.get<{ total: number; violations: Violation[] }>(`/seasons/${seasonId}/violations`)

export const getFairness = (seasonId: number) =>
  api.get(`/seasons/${seasonId}/fairness`)
