<script setup>
defineProps({
  message: { type: String, default: "" },
  type: { type: String, default: "error" },
});
</script>

<template>
  <v-alert
    v-if="message"
    :type="type"
    variant="tonal"
    density="comfortable"
    class="app-alert"
    role="alert"
  >
    {{ message }}
  </v-alert>
</template>
