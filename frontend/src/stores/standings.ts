import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { Standing } from '../types'
import { getStandings } from '../api/standings'

export const useStandingsStore = defineStore('standings', () => {
  const standings = ref<Standing[]>([])
  const loading = ref(false)

  async function fetchStandings(seasonId: number) {
    loading.value = true
    try {
      const { data } = await getStandings(seasonId)
      standings.value = data
    } finally {
      loading.value = false
    }
  }

  return { standings, loading, fetchStandings }
})
