<script setup>
defineProps({ name: { type: String, required: true } });
</script>

<template>
  <svg
    class="ui-icon"
    viewBox="0 0 24 24"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
    stroke="currentColor"
    stroke-width="1.7"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
    focusable="false"
  >
    <template v-if="name === 'arrow-up-right'">
      <path d="M7 17 17 7M7 7h10v10" />
    </template>
    <template v-else-if="name === 'arrow-left'">
      <path d="M19 12H5m7-7-7 7 7 7" />
    </template>
    <template v-else-if="name === 'plus'">
      <path d="M12 5v14M5 12h14" />
    </template>
    <template v-else-if="name === 'clock'">
      <circle cx="12" cy="12" r="9" />
      <path d="M12 7v5l3 2" />
    </template>
    <template v-else-if="name === 'pin'">
      <path d="M19 10c0 5-7 10-7 10S5 15 5 10a7 7 0 1 1 14 0Z" />
      <circle cx="12" cy="10" r="2" />
    </template>
    <template v-else-if="name === 'spark'">
      <path d="M12 2v20M2 12h20M5 5l14 14M19 5 5 19" />
    </template>
    <template v-else-if="name === 'diamond'">
      <path d="m12 3 9 9-9 9-9-9 9-9Z" />
      <path d="m12 7 5 5-5 5-5-5 5-5Z" />
    </template>
    <template v-else-if="name === 'circle'">
      <circle cx="12" cy="12" r="7" fill="currentColor" stroke="none" />
    </template>
    <template v-else-if="name === 'star'">
      <path
        d="M12 3c1.3 5.3 3.7 7.7 9 9-5.3 1.3-7.7 3.7-9 9-1.3-5.3-3.7-7.7-9-9 5.3-1.3 7.7-3.7 9-9Z"
        fill="currentColor"
        stroke="none"
      />
    </template>
  </svg>
</template>
