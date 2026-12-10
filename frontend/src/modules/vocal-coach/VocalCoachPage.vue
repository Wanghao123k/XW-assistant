<template>
  <main class="vocal-coach" aria-labelledby="vocal-coach-status">
    <h2 id="vocal-coach-status">声乐练习即将开放</h2>
    <p>录音和声音分析功能尚未接入。</p>
  </main>
</template>

<style scoped>
.vocal-coach {
  padding: 16px;
  border: 2px solid var(--color-ink);
  border-radius: 16px;
  background: var(--color-peach);
}

.vocal-coach h2 {
  margin: 0;
  font-size: 20px;
  line-height: 1.4;
}

.vocal-coach p {
  margin: 8px 0 0;
  font-size: 16px;
  line-height: 1.75;
}

@media (min-width: 640px) {
  .vocal-coach {
    padding: 24px;
  }
}
</style>
