<template><div v-for="warrior in warriors" :key="warrior.id" class="warrior"><strong>{{ warrior.name }}</strong><div>Раса: {{ warrior.race_display || warrior.race }}</div><div>Уровень: {{ warrior.level }}</div></div></template>
<script>export default { props: { warriors: { type: Array, required: true } } }</script>
