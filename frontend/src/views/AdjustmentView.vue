<template>
  <div class="adjustment-view">
    <el-row :gutter="16">
      <el-col :span="16">
        <el-card>
          <template #header>
            <el-row align="middle" justify="space-between">
              <span>赛程调整 — 拖拽比赛到不同轮次</span>
              <el-select v-model="seasonId" placeholder="赛季" size="small" @change="loadData">
                <el-option v-for="s in seasons" :key="s.id" :label="s.name" :value="s.id" />
              </el-select>
            </el-row>
          </template>

          <div class="rounds-grid" v-loading="loading">
            <div v-for="r in rounds" :key="r" class="round-column">
              <div class="round-header">第 {{ r }} 轮</div>
              <draggable
                :list="roundMatches[r]"
                :group="'matches'"
                item-key="id"
                class="drag-zone"
                @change="(evt: any) => onDragChange(r, evt)"
              >
                <template #item="{ element }">
                  <div class="drag-match-card" :class="{ violated: violatedMatchIds.has(element.id) }">
                    <div class="drag-match-teams">
                      <span>{{ element.home_team?.name?.slice(0, 4) || element.home_team_id }}</span>
                      <span class="drag-vs">vs</span>
                      <span>{{ element.away_team?.name?.slice(0, 4) || element.away_team_id }}</span>
                    </div>
                    <div class="drag-match-date">{{ element.match_date || '' }}</div>
                  </div>
                </template>
              </draggable>
            </div>
          </div>
        </el-card>
      </el-col>

      <el-col :span="8">
        <el-card>
          <template #header>约束违规检测</template>
          <div v-if="violations.length === 0">
            <el-result icon="success" title="无违规" sub-title="当前赛程满足所有约束" />
          </div>
          <div v-else>
            <el-alert
              v-for="(v, i) in violations"
              :key="i"
              :title="v.constraint"
              :description="v.description"
              type="warning"
              show-icon
              :closable="false"
              style="margin-bottom: 8px"
            />
          </div>
        </el-card>

        <el-card style="margin-top: 16px">
          <template #header>休息公平性分析</template>
          <div v-if="fairness">
            <p>整体公平分数: <strong>{{ fairness.overall_fairness_score }}</strong> (越低越公平)</p>
            <el-table :data="fairnessTable" size="small" stripe>
              <el-table-column label="队伍ID" prop="team_id" width="70" />
              <el-table-column label="平均间隔" prop="mean_gap" width="80" />
              <el-table-column label="标准差" prop="std_gap" width="70" />
              <el-table-column label="最小" prop="min_gap" width="60" />
              <el-table-column label="最大" prop="max_gap" width="60" />
            </el-table>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- Violation confirm dialog -->
    <el-dialog v-model="showViolationDialog" title="检测到约束冲突" width="500px" :close-on-click-modal="false">
      <el-alert type="error" :closable="false" style="margin-bottom: 12px">
        <template #title>此调整将产生以下约束违规：</template>
      </el-alert>
      <div v-for="(v, i) in pendingViolations" :key="i" style="margin-bottom: 8px">
        <el-tag type="danger" size="small">{{ v.constraint }}</el-tag>
        <span style="margin-left: 8px; font-size: 13px">{{ v.description }}</span>
      </div>
      <template #footer>
        <el-button @click="revertPendingMove">撤回调整</el-button>
        <el-button type="warning" @click="forceApplyMove">强制应用</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import draggable from 'vuedraggable'
import api from '../api/index'
import { getSchedule, validateMove, adjustMatch, getViolations, getFairness } from '../api/schedule'
import type { Season, Match, Violation, FairnessReport } from '../types'

const seasonId = ref<number | null>(null)
const seasons = ref<Season[]>([])
const matches = ref<Match[]>([])
const violations = ref<Violation[]>([])
const fairness = ref<FairnessReport | null>(null)
const loading = ref(false)

const showViolationDialog = ref(false)
const pendingViolations = ref<Violation[]>([])
const pendingMove = ref<{ match: Match; fromRound: number; toRound: number } | null>(null)

const rounds = computed(() => {
  const rs = [...new Set(matches.value.map(m => m.round))].sort((a, b) => a - b)
  return rs
})

const roundMatches: Record<number, Match[]> = reactive({})

const violatedMatchIds = computed(() => {
  const ids = new Set<number>()
  return ids
})

const fairnessTable = computed(() => {
  if (!fairness.value) return []
  return Object.entries(fairness.value.per_team).map(([id, stats]) => ({
    team_id: id,
    ...stats,
  }))
})

function buildRoundMatches() {
  for (const key of Object.keys(roundMatches)) {
    delete roundMatches[Number(key)]
  }
  for (const m of matches.value) {
    if (!roundMatches[m.round]) roundMatches[m.round] = []
    roundMatches[m.round].push(m)
  }
}

async function onDragChange(targetRound: number, evt: any) {
  if (!evt.added || !seasonId.value) return

  const match: Match = evt.added.element
  const oldRound = match.round

  if (oldRound === targetRound) return

  // Validate before committing
  const { data: validation } = await validateMove(seasonId.value, match.id, targetRound)

  if (validation.valid) {
    // No violations - apply directly
    await adjustMatch(seasonId.value, match.id, targetRound)
    match.round = targetRound
    ElMessage.success('调整成功，无约束冲突')
    await refreshViolationsAndFairness()
  } else {
    // Violations detected - show dialog, let user decide
    pendingViolations.value = validation.violations
    pendingMove.value = { match, fromRound: oldRound, toRound: targetRound }
    showViolationDialog.value = true
  }
}

function revertPendingMove() {
  if (!pendingMove.value) return
  const { match, fromRound, toRound } = pendingMove.value

  // Move the match back in the UI
  const targetList = roundMatches[toRound]
  if (targetList) {
    const idx = targetList.findIndex(m => m.id === match.id)
    if (idx >= 0) targetList.splice(idx, 1)
  }
  if (!roundMatches[fromRound]) roundMatches[fromRound] = []
  roundMatches[fromRound].push(match)

  pendingMove.value = null
  pendingViolations.value = []
  showViolationDialog.value = false
  ElMessage.info('已撤回调整')
}

async function forceApplyMove() {
  if (!pendingMove.value || !seasonId.value) return
  const { match, toRound } = pendingMove.value

  await adjustMatch(seasonId.value, match.id, toRound)
  match.round = toRound

  pendingMove.value = null
  pendingViolations.value = []
  showViolationDialog.value = false
  ElMessage.warning('已强制应用（存在约束违规）')
  await refreshViolationsAndFairness()
}

async function refreshViolationsAndFairness() {
  if (!seasonId.value) return
  const [violRes, fairRes] = await Promise.all([
    getViolations(seasonId.value),
    getFairness(seasonId.value),
  ])
  violations.value = violRes.data.violations
  fairness.value = fairRes.data
}

async function loadData() {
  if (!seasonId.value) return
  loading.value = true
  try {
    const [schedRes, violRes, fairRes] = await Promise.all([
      getSchedule(seasonId.value),
      getViolations(seasonId.value),
      getFairness(seasonId.value),
    ])
    matches.value = schedRes.data
    violations.value = violRes.data.violations
    fairness.value = fairRes.data
    buildRoundMatches()
  } finally {
    loading.value = false
  }
}

onMounted(async () => {
  const { data } = await api.get<Season[]>('/seasons')
  seasons.value = data
  if (seasons.value.length > 0) {
    seasonId.value = seasons.value[0].id
    await loadData()
  }
})
</script>

<style scoped>
.adjustment-view { padding: 16px; }

.rounds-grid {
  display: flex;
  gap: 12px;
  overflow-x: auto;
  padding-bottom: 12px;
}

.round-column {
  min-width: 160px;
  flex: 0 0 160px;
}

.round-header {
  text-align: center;
  font-weight: 600;
  font-size: 13px;
  padding: 6px 0;
  background: #409eff;
  color: #fff;
  border-radius: 4px 4px 0 0;
}

.drag-zone {
  min-height: 120px;
  border: 1px dashed #dcdfe6;
  border-top: none;
  border-radius: 0 0 4px 4px;
  padding: 6px;
  background: #fafafa;
}

.drag-match-card {
  padding: 6px 8px;
  margin-bottom: 6px;
  background: #fff;
  border: 1px solid #e4e7ed;
  border-radius: 4px;
  cursor: grab;
  transition: box-shadow 0.2s;
}

.drag-match-card:hover {
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.drag-match-card:active {
  cursor: grabbing;
}

.drag-match-card.violated {
  border-color: #e6a23c;
  background: #fdf6ec;
}

.drag-match-teams {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 12px;
  font-weight: 500;
}

.drag-vs {
  color: #999;
  font-weight: normal;
  font-size: 10px;
}

.drag-match-date {
  font-size: 10px;
  color: #999;
  margin-top: 2px;
  text-align: center;
}
</style>
