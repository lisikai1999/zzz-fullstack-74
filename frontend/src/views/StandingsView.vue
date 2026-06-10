<template>
  <div class="standings-view">
    <el-card>
      <template #header>
        <el-row align="middle" justify="space-between">
          <div style="display: flex; align-items: center; gap: 12px">
            <span>积分榜</span>
            <el-tag v-if="lastUpdated" size="small" type="info">{{ lastUpdated }}</el-tag>
          </div>
          <div style="display: flex; align-items: center; gap: 8px">
            <el-button size="small" :icon="Refresh" circle @click="loadStandings" :loading="store.loading" />
            <el-select v-model="seasonId" placeholder="选择赛季" size="small" @change="loadStandings">
              <el-option v-for="s in seasons" :key="s.id" :label="s.name" :value="s.id" />
            </el-select>
          </div>
        </el-row>
      </template>

      <el-table :data="store.standings" stripe v-loading="store.loading">
        <el-table-column label="排名" prop="position" width="60" />
        <el-table-column label="球队" min-width="120">
          <template #default="{ row }">
            <span>{{ row.team?.name || `队伍${row.team_id}` }}</span>
          </template>
        </el-table-column>
        <el-table-column label="场" prop="played" width="50" />
        <el-table-column label="胜" prop="won" width="50" />
        <el-table-column label="平" prop="drawn" width="50" />
        <el-table-column label="负" prop="lost" width="50" />
        <el-table-column label="进球" prop="goals_for" width="60" />
        <el-table-column label="失球" prop="goals_against" width="60" />
        <el-table-column label="净胜" prop="goal_difference" width="60" />
        <el-table-column label="积分" prop="points" width="60">
          <template #default="{ row }">
            <strong>{{ row.points }}</strong>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onActivated, watch } from 'vue'
import { useRoute } from 'vue-router'
import { Refresh } from '@element-plus/icons-vue'
import { useStandingsStore } from '../stores/standings'
import api from '../api/index'
import type { Season } from '../types'

const store = useStandingsStore()
const route = useRoute()
const seasonId = ref<number | null>(null)
const seasons = ref<Season[]>([])
const lastUpdated = ref('')

function updateTimestamp() {
  const now = new Date()
  lastUpdated.value = `${now.getHours().toString().padStart(2, '0')}:${now.getMinutes().toString().padStart(2, '0')}:${now.getSeconds().toString().padStart(2, '0')} 更新`
}

async function loadStandings() {
  if (seasonId.value) {
    await store.fetchStandings(seasonId.value)
    updateTimestamp()
  }
}

// Re-fetch standings whenever this route becomes active
watch(() => route.path, (newPath) => {
  if (newPath === '/standings' && seasonId.value) {
    loadStandings()
  }
})

// Also refresh if standings store data changes externally (e.g. from ScheduleView score update)
watch(() => store.standings, () => {
  updateTimestamp()
})

onMounted(async () => {
  const { data } = await api.get<Season[]>('/seasons')
  seasons.value = data
  if (seasons.value.length > 0) {
    seasonId.value = seasons.value[0].id
    await loadStandings()
  }
})
</script>

<style scoped>
.standings-view { padding: 16px; max-width: 900px; margin: 0 auto; }
</style>
