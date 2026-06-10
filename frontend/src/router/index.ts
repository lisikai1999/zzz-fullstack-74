import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  { path: '/', redirect: '/schedule' },
  { path: '/schedule', name: 'Schedule', component: () => import('../views/ScheduleView.vue') },
  { path: '/standings', name: 'Standings', component: () => import('../views/StandingsView.vue') },
  { path: '/knockout', name: 'Knockout', component: () => import('../views/KnockoutView.vue') },
  { path: '/adjustment', name: 'Adjustment', component: () => import('../views/AdjustmentView.vue') },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

export default router
