<template><div><h1>Портал информации о воинах</h1><p>Компоненты Vue, маршрутизация и работа с API.</p><br><v-btn color="green-darken-2" @click="fetchWarriors">Получить список воинов</v-btn><p v-if="error" class="error">{{ error }}</p><br><br><warrior-form @created="fetchWarriors" /><br><h2>Воины</h2><warrior-list :warriors="warriors" /></div></template>
<script>
import axios from 'axios'
import WarriorForm from '../components/WarriorForm.vue'
import WarriorList from '../components/WarriorList.vue'

export default {
  components: { WarriorForm, WarriorList },
  data() { return { warriors: [], error: '' } },
  methods: {
    async fetchWarriors() {
      try {
        const response = await axios.get('http://127.0.0.1:8005/api/warriors/')
        this.warriors = response.data.results || response.data
        this.error = ''
      } catch (error) {
        this.error = error.response ? JSON.stringify(error.response.data) : 'Не удалось получить список воинов.'
      }
    },
  },
  mounted() { this.fetchWarriors() },
}
</script>
