<template>
  <div class="knockout-view">
    <el-card>
      <template #header>
        <el-row align="middle" justify="space-between">
          <span>淘汰赛对阵</span>
          <div>
            <el-select v-model="seasonId" placeholder="赛季" size="small" style="margin-right: 8px" @change="loadBracket">
              <el-option v-for="s in seasons" :key="s.id" :label="s.name" :value="s.id" />
            </el-select>
            <el-button size="small" type="primary" @click="doGenerate">生成淘汰赛</el-button>
          </div>
        </el-row>
      </template>

      <div class="bracket-wrapper" v-if="tiesByStage.QF.length > 0" ref="bracketRef">
        <svg class="bracket-lines" :width="svgWidth" :height="svgHeight">
          <path
            v-for="(line, i) in connectorLines"
            :key="i"
            :d="line"
            fill="none"
            stroke="#c0c4cc"
            stroke-width="2"
          />
        </svg>

        <div class="bracket-grid">
          <!-- Quarter Finals -->
          <div class="bracket-stage">
            <h4>四分之一决赛</h4>
            <div class="stage-ties">
              <div v-for="tie in tiesByStage.QF" :key="tie.matchNumber" class="bracket-tie" :ref="el => setTieRef('QF', tie.matchNumber, el)">
                <div v-for="leg in tie.legs" :key="leg.id" class="bracket-leg">
                  <div class="bracket-team" :class="{ winner: leg.winner_team_id && leg.winner_team_id === leg.home_team_id }">
                    <span class="team-name">{{ leg.home_team?.name || 'TBD' }}</span>
                    <span class="team-score">{{ leg.home_score ?? '-' }}</span>
                  </div>
                  <div class="bracket-team" :class="{ winner: leg.winner_team_id && leg.winner_team_id === leg.away_team_id }">
                    <span class="team-name">{{ leg.away_team?.name || 'TBD' }}</span>
                    <span class="team-score">{{ leg.away_score ?? '-' }}</span>
                  </div>
                  <div class="leg-label">第{{ leg.leg }}回合</div>
                </div>
              </div>
            </div>
          </div>

          <!-- Semi Finals -->
          <div class="bracket-stage">
            <h4>半决赛</h4>
            <div class="stage-ties">
              <div v-for="tie in tiesByStage.SF" :key="tie.matchNumber" class="bracket-tie" :ref="el => setTieRef('SF', tie.matchNumber, el)">
                <div v-for="leg in tie.legs" :key="leg.id" class="bracket-leg">
                  <div class="bracket-team" :class="{ winner: leg.winner_team_id && leg.winner_team_id === leg.home_team_id }">
                    <span class="team-name">{{ leg.home_team?.name || 'TBD' }}</span>
                    <span class="team-score">{{ leg.home_score ?? '-' }}</span>
                  </div>
                  <div class="bracket-team" :class="{ winner: leg.winner_team_id && leg.winner_team_id === leg.away_team_id }">
                    <span class="team-name">{{ leg.away_team?.name || 'TBD' }}</span>
                    <span class="team-score">{{ leg.away_score ?? '-' }}</span>
                  </div>
                  <div class="leg-label">第{{ leg.leg }}回合</div>
                </div>
              </div>
            </div>
          </div>

          <!-- Final -->
          <div class="bracket-stage">
            <h4>决赛</h4>
            <div class="stage-ties">
              <div v-for="tie in tiesByStage.F" :key="tie.matchNumber" class="bracket-tie" :ref="el => setTieRef('F', tie.matchNumber, el)">
                <div v-for="leg in tie.legs" :key="leg.id" class="bracket-leg">
                  <div class="bracket-team" :class="{ winner: leg.winner_team_id && leg.winner_team_id === leg.home_team_id }">
                    <span class="team-name">{{ leg.home_team?.name || 'TBD' }}</span>
                    <span class="team-score">{{ leg.home_score ?? '-' }}</span>
                  </div>
                  <div class="bracket-team" :class="{ winner: leg.winner_team_id && leg.winner_team_id === leg.away_team_id }">
                    <span class="team-name">{{ leg.away_team?.name || 'TBD' }}</span>
                    <span class="team-score">{{ leg.away_score ?? '-' }}</span>
                  </div>
                  <div class="leg-label">第{{ leg.leg }}回合</div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
      <el-empty v-else description="暂无淘汰赛数据" />
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onBeforeUnmount, nextTick } from 'vue'
import { ElMessage } from 'element-plus'
import { useKnockoutStore } from '../stores/knockout'
import api from '../api/index'
import type { Season, KnockoutMatch } from '../types'

const store = useKnockoutStore()
const seasonId = ref<number | null>(null)
const seasons = ref<Season[]>([])
const bracketRef = ref<HTMLElement | null>(null)
const tieRefs: Record<string, HTMLElement | null> = {}
const connectorLines = ref<string[]>([])
const svgWidth = ref(900)
const svgHeight = ref(600)

interface Tie {
  matchNumber: number
  legs: KnockoutMatch[]
}

const tiesByStage = computed(() => {
  const result: Record<string, Tie[]> = { QF: [], SF: [], F: [] }
  const grouped: Record<string, Record<number, KnockoutMatch[]>> = { QF: {}, SF: {}, F: {} }

  for (const m of store.bracket) {
    if (!grouped[m.stage]) grouped[m.stage] = {}
    if (!grouped[m.stage][m.match_number]) grouped[m.stage][m.match_number] = []
    grouped[m.stage][m.match_number].push(m)
  }

  for (const stage of ['QF', 'SF', 'F']) {
    for (const [mn, legs] of Object.entries(grouped[stage] || {})) {
      result[stage].push({
        matchNumber: Number(mn),
        legs: legs.sort((a, b) => a.leg - b.leg),
      })
    }
    result[stage].sort((a, b) => a.matchNumber - b.matchNumber)
  }
  return result
})

function setTieRef(stage: string, matchNumber: number, el: any) {
  if (el) tieRefs[`${stage}-${matchNumber}`] = el as HTMLElement
}

function computeConnectors() {
  if (!bracketRef.value) return
  const lines: string[] = []
  const parentRect = bracketRef.value.getBoundingClientRect()

  // Update SVG dimensions to match container
  svgWidth.value = parentRect.width
  svgHeight.value = parentRect.height

  // QF -> SF connections: QF1,QF2 -> SF1; QF3,QF4 -> SF2
  const qfToSf: [number[], number][] = [[[1, 2], 1], [[3, 4], 2]]
  for (const [qfNums, sfNum] of qfToSf) {
    const targetEl = tieRefs[`SF-${sfNum}`]
    if (!targetEl) continue
    const targetRect = targetEl.getBoundingClientRect()
    const tx = targetRect.left - parentRect.left
    const ty = targetRect.top - parentRect.top + targetRect.height / 2

    for (const qfNum of qfNums) {
      const sourceEl = tieRefs[`QF-${qfNum}`]
      if (!sourceEl) continue
      const sourceRect = sourceEl.getBoundingClientRect()
      const sx = sourceRect.right - parentRect.left
      const sy = sourceRect.top - parentRect.top + sourceRect.height / 2
      const midX = (sx + tx) / 2
      lines.push(`M ${sx} ${sy} C ${midX} ${sy}, ${midX} ${ty}, ${tx} ${ty}`)
    }
  }

  // SF -> F connections: SF1, SF2 -> F1
  const finalEl = tieRefs['F-1']
  if (finalEl) {
    const targetRect = finalEl.getBoundingClientRect()
    const tx = targetRect.left - parentRect.left
    const ty = targetRect.top - parentRect.top + targetRect.height / 2

    for (const sfNum of [1, 2]) {
      const sourceEl = tieRefs[`SF-${sfNum}`]
      if (!sourceEl) continue
      const sourceRect = sourceEl.getBoundingClientRect()
      const sx = sourceRect.right - parentRect.left
      const sy = sourceRect.top - parentRect.top + sourceRect.height / 2
      const midX = (sx + tx) / 2
      lines.push(`M ${sx} ${sy} C ${midX} ${sy}, ${midX} ${ty}, ${tx} ${ty}`)
    }
  }

  connectorLines.value = lines
}

function onResize() {
  computeConnectors()
}

async function loadBracket() {
  if (seasonId.value) {
    await store.fetchBracket(seasonId.value)
    await nextTick()
    setTimeout(computeConnectors, 100)
  }
}

async function doGenerate() {
  if (!seasonId.value) {
    ElMessage.warning('请先选择赛季')
    return
  }
  try {
    await store.generate(seasonId.value)
    ElMessage.success('淘汰赛对阵已生成')
    await nextTick()
    setTimeout(computeConnectors, 100)
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '生成失败')
  }
}

onMounted(async () => {
  window.addEventListener('resize', onResize)
  const { data } = await api.get<Season[]>('/seasons')
  seasons.value = data
  if (seasons.value.length > 0) {
    seasonId.value = seasons.value[0].id
    await loadBracket()
  }
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', onResize)
})
</script>

<style scoped>
.knockout-view { padding: 16px; }

.bracket-wrapper {
  position: relative;
  overflow-x: auto;
  padding: 20px 0;
}

.bracket-lines {
  position: absolute;
  top: 0;
  left: 0;
  pointer-events: none;
  z-index: 1;
}

.bracket-grid {
  display: grid;
  grid-template-columns: 1fr 1fr 1fr;
  gap: 40px;
  position: relative;
  z-index: 2;
  min-width: 750px;
}

.bracket-stage h4 {
  text-align: center;
  margin-bottom: 16px;
  color: #409eff;
  font-size: 14px;
}

.stage-ties {
  display: flex;
  flex-direction: column;
  justify-content: space-around;
  min-height: 400px;
  gap: 16px;
}

.bracket-tie {
  border: 1px solid #e4e7ed;
  border-radius: 8px;
  padding: 10px;
  background: #fafafa;
}

.bracket-leg {
  margin-bottom: 6px;
  padding-bottom: 6px;
  border-bottom: 1px dashed #eee;
}

.bracket-leg:last-child {
  margin-bottom: 0;
  padding-bottom: 0;
  border-bottom: none;
}

.bracket-team {
  display: flex;
  justify-content: space-between;
  padding: 3px 8px;
  border-radius: 4px;
  font-size: 12px;
  margin-bottom: 2px;
}

.bracket-team.winner {
  background: #e1f3d8;
  font-weight: bold;
}

.team-name {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.team-score {
  font-weight: bold;
  min-width: 16px;
  text-align: center;
  margin-left: 8px;
}

.leg-label {
  text-align: center;
  font-size: 10px;
  color: #999;
  margin-top: 2px;
}
</style>
