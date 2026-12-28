import { createApp } from 'vue'
import { createRouter, createWebHistory } from 'vue-router'
import { createVuetify } from 'vuetify'
import * as components from 'vuetify/components'
import * as directives from 'vuetify/directives'
import 'vuetify/styles'
import App from './App.vue'
import Hello from './components/Hello.vue'
import Warriors from './views/Warriors.vue'

const router = createRouter({ history: createWebHistory(), routes: [{ path: '/', redirect: '/warriors' }, { path: '/hi', component: Hello }, { path: '/warriors', component: Warriors }] })

createApp(App).use(router).use(createVuetify({ components, directives })).mount('#app')
