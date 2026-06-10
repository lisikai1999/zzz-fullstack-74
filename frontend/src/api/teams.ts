import api from './index'
import type { Team, Venue } from '../types'

export const getTeams = () => api.get<Team[]>('/teams')
export const createTeam = (data: { name: string; city: string; venue_id: number }) =>
  api.post<Team>('/teams', data)

export const getVenues = () => api.get<Venue[]>('/venues')
export const createVenue = (data: { name: string; city: string; max_matches_per_day: number }) =>
  api.post<Venue>('/venues', data)
