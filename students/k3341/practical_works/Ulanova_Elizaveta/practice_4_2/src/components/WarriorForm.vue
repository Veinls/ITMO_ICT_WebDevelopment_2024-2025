<template><form @submit.prevent="createWarrior"><h2>Создание воина</h2><v-text-field v-model="warrior.name" label="Имя" variant="outlined" required maxlength="120" /><v-select v-model="warrior.race" :items="[{title:'Студент',value:'s'},{title:'Разработчик',value:'d'},{title:'Тимлид',value:'t'}]" label="Раса" variant="outlined" required /><v-btn type="submit" color="green-darken-2" :loading="saving">Создать</v-btn><p v-if="error" class="error">{{ error }}</p></form></template>
<script>
import axios from 'axios'

export default {
  emits: ['created'],
  data() { return { warrior: { name: '', race: '' }, saving: false, error: '' } },
  methods: {
    async createWarrior() {
      this.saving = true
      this.error = ''
      try {
        await axios.post('http://127.0.0.1:8005/api/warriors/', this.warrior)
        this.warrior = { name: '', race: '' }
        this.$emit('created')
      } catch (error) {
        this.error = error.response ? JSON.stringify(error.response.data) : 'Не удалось связаться с сервером.'
      } finally {
        this.saving = false
      }
    },
  },
}
</script>
