import api from './index'
import type { Standing } from '../types'

export const getStandings = (seasonId: number) =>
  api.get<Standing[]>(`/seasons/${seasonId}/standings`)
