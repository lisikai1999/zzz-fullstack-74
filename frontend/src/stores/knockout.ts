import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { KnockoutMatch } from '../types'
import { getKnockout, generateKnockout } from '../api/knockout'

export const useKnockoutStore = defineStore('knockout', () => {
  const bracket = ref<KnockoutMatch[]>([])
  const loading = ref(false)

  async function fetchBracket(seasonId: number) {
    loading.value = true
    try {
      const { data } = await getKnockout(seasonId)
      bracket.value = data
    } finally {
      loading.value = false
    }
  }

  async function generate(seasonId: number) {
    loading.value = true
    try {
      const { data } = await generateKnockout(seasonId)
      bracket.value = data
    } finally {
      loading.value = false
    }
  }

  return { bracket, loading, fetchBracket, generate }
})
