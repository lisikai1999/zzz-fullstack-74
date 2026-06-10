<template>
  <div class="schedule-view">
    <el-card class="controls">
      <el-row :gutter="16" align="middle">
        <el-col :span="6">
          <el-select v-model="seasonId" placeholder="选择赛季" @change="loadSchedule">
            <el-option v-for="s in seasons" :key="s.id" :label="s.name" :value="s.id" />
          </el-select>
        </el-col>
        <el-col :span="4">
          <el-button type="primary" @click="showGenerateDialog = true">生成赛程</el-button>
        </el-col>
      </el-row>
    </el-card>

    <el-tabs v-model="viewMode" class="mt-4">
      <el-tab-pane label="按轮次" name="round">
        <div v-for="r in rounds" :key="r" class="round-section">
          <h3>第 {{ r }} 轮</h3>
          <el-row :gutter="12">
            <el-col :span="8" v-for="match in matchesByRound[r]" :key="match.id">
              <el-card shadow="hover" class="match-card" @click="openScoreDialog(match)">
                <div class="match-teams">
                  <span class="team home">{{ match.home_team?.name || `队伍${match.home_team_id}` }}</span>
                  <span class="score" v-if="match.status === 'played'">
                    {{ match.home_score }} - {{ match.away_score }}
                  </span>
                  <span class="vs" v-else>VS</span>
                  <span class="team away">{{ match.away_team?.name || `队伍${match.away_team_id}` }}</span>
                </div>
                <div class="match-info">
                  <el-tag size="small" :type="match.leg === 1 ? 'primary' : 'warning'">
                    {{ match.leg === 1 ? '首回合' : '次回合' }}
                  </el-tag>
                  <span v-if="match.match_date">{{ match.match_date }}</span>
                </div>
              </el-card>
            </el-col>
          </el-row>
        </div>
      </el-tab-pane>

      <el-tab-pane label="按日期" name="date">
        <div v-for="[dateStr, dateMatches] in matchesByDate" :key="dateStr" class="date-section">
          <h3>{{ dateStr }}</h3>
          <el-table :data="dateMatches" stripe size="small">
            <el-table-column label="主队" prop="home_team.name" />
            <el-table-column label="比分" width="100">
              <template #default="{ row }">
                <span v-if="row.status === 'played'">{{ row.home_score }} - {{ row.away_score }}</span>
                <span v-else>-</span>
              </template>
            </el-table-column>
            <el-table-column label="客队" prop="away_team.name" />
            <el-table-column label="轮次" prop="round" width="80" />
          </el-table>
        </div>
      </el-tab-pane>

      <el-tab-pane label="日历" name="calendar">
        <div class="calendar-container">
          <el-calendar v-model="calendarDate">
            <template #date-cell="{ data }">
              <div class="calendar-cell">
                <span class="calendar-day">{{ data.day.split('-')[2] }}</span>
                <div class="calendar-matches" v-if="calendarMatchMap[data.day]">
                  <el-tooltip
                    v-for="match in calendarMatchMap[data.day]"
                    :key="match.id"
                    :content="`${match.home_team?.name || '?'} vs ${match.away_team?.name || '?'}${match.status === 'played' ? ` (${match.home_score}-${match.away_score})` : ''}`"
                    placement="top"
                  >
                    <div
                      class="calendar-match-item"
                      :class="{ played: match.status === 'played' }"
                    >
                      <span class="cal-home">{{ match.home_team?.name || '?' }}</span>
                      <span class="cal-score" v-if="match.status === 'played'">
                        {{ match.home_score }}-{{ match.away_score }}
                      </span>
                      <span class="cal-score" v-else>vs</span>
                      <span class="cal-away">{{ match.away_team?.name || '?' }}</span>
                    </div>
                  </el-tooltip>
                </div>
              </div>
            </template>
          </el-calendar>
        </div>
      </el-tab-pane>
    </el-tabs>

    <el-dialog v-model="showGenerateDialog" title="生成赛程" width="400px">
      <el-form>
        <el-form-item label="参赛球队">
          <el-select v-model="selectedTeams" multiple placeholder="选择球队" style="width: 100%">
            <el-option v-for="t in teams" :key="t.id" :label="t.name" :value="t.id" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showGenerateDialog = false">取消</el-button>
        <el-button type="primary" @click="doGenerate" :loading="store.loading">生成</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="showScoreDialog" title="录入比分" width="360px">
      <div v-if="scoreMatch" class="score-dialog-content">
        <div class="score-teams">
          <span class="score-team-name">{{ scoreMatch.home_team?.name || '主队' }}</span>
          <span class="score-team-name">{{ scoreMatch.away_team?.name || '客队' }}</span>
        </div>
        <div class="score-inputs">
          <el-input-number v-model="scoreHome" :min="0" size="large" />
          <span class="score-divider">:</span>
          <el-input-number v-model="scoreAway" :min="0" size="large" />
        </div>
      </div>
      <template #footer>
        <el-button @click="showScoreDialog = false">取消</el-button>
        <el-button type="primary" @click="doRecordScore">确认</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { useScheduleStore } from '../stores/schedule'
import { useStandingsStore } from '../stores/standings'
import { getTeams } from '../api/teams'
import { updateScore } from '../api/schedule'
import api from '../api/index'
import type { Team, Season, Match } from '../types'

const store = useScheduleStore()
const standingsStore = useStandingsStore()
const seasonId = ref<number | null>(null)
const seasons = ref<Season[]>([])
const teams = ref<Team[]>([])
const selectedTeams = ref<number[]>([])
const showGenerateDialog = ref(false)
const viewMode = ref('round')
const calendarDate = ref(new Date())
const showScoreDialog = ref(false)
const scoreMatch = ref<Match | null>(null)
const scoreHome = ref(0)
const scoreAway = ref(0)

const rounds = computed(() => {
  const rs = [...new Set(store.matches.map(m => m.round))].sort((a, b) => a - b)
  return rs
})

const matchesByRound = computed(() => {
  const map: Record<number, Match[]> = {}
  for (const m of store.matches) {
    if (!map[m.round]) map[m.round] = []
    map[m.round].push(m)
  }
  return map
})

const matchesByDate = computed(() => {
  const map = new Map<string, Match[]>()
  for (const m of store.matches) {
    const d = m.match_date || 'TBD'
    if (!map.has(d)) map.set(d, [])
    map.get(d)!.push(m)
  }
  return [...map.entries()].sort((a, b) => a[0].localeCompare(b[0]))
})

const calendarMatchMap = computed(() => {
  const map: Record<string, Match[]> = {}
  for (const m of store.matches) {
    if (m.match_date) {
      if (!map[m.match_date]) map[m.match_date] = []
      map[m.match_date].push(m)
    }
  }
  return map
})

async function loadSchedule() {
  if (seasonId.value) {
    await store.fetchSchedule(seasonId.value)
  }
}

async function doGenerate() {
  if (!seasonId.value || selectedTeams.value.length < 2) {
    ElMessage.warning('请选择赛季和至少2支球队')
    return
  }
  await store.generate(seasonId.value, selectedTeams.value)
  showGenerateDialog.value = false
  ElMessage.success('赛程生成成功')
}

function openScoreDialog(match: Match) {
  scoreMatch.value = match
  scoreHome.value = match.home_score ?? 0
  scoreAway.value = match.away_score ?? 0
  showScoreDialog.value = true
}

async function doRecordScore() {
  if (!seasonId.value || !scoreMatch.value) return
  await updateScore(seasonId.value, scoreMatch.value.id, scoreHome.value, scoreAway.value)
  scoreMatch.value.home_score = scoreHome.value
  scoreMatch.value.away_score = scoreAway.value
  scoreMatch.value.status = 'played'
  showScoreDialog.value = false
  ElMessage.success('比分已录入，积分榜已更新')
  // Auto-refresh standings
  standingsStore.fetchStandings(seasonId.value)
}

onMounted(async () => {
  const [seasonsRes, teamsRes] = await Promise.all([
    api.get<Season[]>('/seasons'),
    getTeams(),
  ])
  seasons.value = seasonsRes.data
  teams.value = teamsRes.data
  if (seasons.value.length > 0) {
    seasonId.value = seasons.value[0].id
    await loadSchedule()
  }
})
</script>

<style scoped>
.schedule-view { padding: 16px; }
.controls { margin-bottom: 16px; }
.mt-4 { margin-top: 16px; }
.round-section { margin-bottom: 24px; }
.date-section { margin-bottom: 24px; }
.match-card { margin-bottom: 8px; }
.match-teams { display: flex; justify-content: space-between; align-items: center; font-size: 14px; }
.match-teams .team { flex: 1; }
.match-teams .team.away { text-align: right; }
.match-teams .vs, .match-teams .score { flex: 0 0 60px; text-align: center; font-weight: bold; }
.match-info { margin-top: 8px; display: flex; justify-content: space-between; align-items: center; font-size: 12px; color: #999; }

.calendar-container { margin-top: 8px; }
.calendar-cell { height: 100%; min-height: 60px; }
.calendar-day { font-size: 12px; color: #606266; }
.calendar-matches { margin-top: 2px; }
.calendar-match-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 11px;
  line-height: 1.8;
  padding: 2px 4px;
  border-radius: 3px;
  background: #ecf5ff;
  margin-bottom: 2px;
  overflow: hidden;
  cursor: default;
}
.calendar-match-item.played { background: #f0f9eb; }
.cal-home, .cal-away {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-weight: 500;
}
.cal-away { text-align: right; }
.cal-score {
  flex: 0 0 auto;
  padding: 0 4px;
  color: #409eff;
  font-weight: bold;
  font-size: 10px;
}

.match-card { cursor: pointer; }
.score-dialog-content { text-align: center; }
.score-teams {
  display: flex;
  justify-content: space-around;
  margin-bottom: 16px;
  font-size: 16px;
  font-weight: 600;
}
.score-inputs {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
}
.score-divider {
  font-size: 24px;
  font-weight: bold;
}
</style>
