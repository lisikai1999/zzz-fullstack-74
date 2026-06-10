import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { Match } from '../types'
import { getSchedule, generateSchedule } from '../api/schedule'

export const useScheduleStore = defineStore('schedule', () => {
  const matches = ref<Match[]>([])
  const loading = ref(false)

  async function fetchSchedule(seasonId: number, round?: number, date?: string) {
    loading.value = true
    try {
      const params: any = {}
      if (round) params.round = round
      if (date) params.date = date
      const { data } = await getSchedule(seasonId, params)
      matches.value = data
    } finally {
      loading.value = false
    }
  }

  async function generate(seasonId: number, teamIds: number[]) {
    loading.value = true
    try {
      const { data } = await generateSchedule(seasonId, teamIds)
      matches.value = data
    } finally {
      loading.value = false
    }
  }

  return { matches, loading, fetchSchedule, generate }
})
