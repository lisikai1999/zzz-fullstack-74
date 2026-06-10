import api from './index'
import type { KnockoutMatch } from '../types'

export const generateKnockout = (seasonId: number) =>
  api.post<KnockoutMatch[]>(`/seasons/${seasonId}/knockout/generate`)

export const getKnockout = (seasonId: number) =>
  api.get<KnockoutMatch[]>(`/seasons/${seasonId}/knockout`)

export const getKnockoutTree = (seasonId: number) =>
  api.get(`/seasons/${seasonId}/knockout/tree`)

export const updateKnockoutScore = (seasonId: number, matchId: number, homeScore: number, awayScore: number) =>
  api.put<KnockoutMatch>(`/seasons/${seasonId}/knockout/matches/${matchId}/score`, {
    home_score: homeScore,
    away_score: awayScore,
  })
