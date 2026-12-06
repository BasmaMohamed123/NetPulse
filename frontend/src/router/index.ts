
import { createRouter, createWebHistory } from 'vue-router'

import AppLayout from '../layouts/AppLayout.vue'
import DashboardView from '../views/DashboardView.vue'
import DevicesView from '../views/DevicesView.vue'
import IncidentsView from '../views/IncidentsView.vue'
import AnalyticsView from '../views/AnalyticsView.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),

  routes: [
    {
      path: '/',
      component: AppLayout,
      children: [
        {
          path: '',
          name: 'dashboard',
          component: DashboardView,
        },
        {
          path: 'devices',
          name: 'devices',
          component: DevicesView,
        },
        {
          path: 'incidents',
          name: 'incidents',
          component: IncidentsView,
        },
        {
          path: 'analytics',
          name: 'analytics',
          component: AnalyticsView,
        },
      ],
    },
  ],
})

export default router
