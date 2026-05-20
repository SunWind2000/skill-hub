import { fileURLToPath, URL } from 'node:url';
import vue from '@vitejs/plugin-vue';
import { defineConfig } from 'vite';

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@{{PROJECT_SCOPE}}/ui': fileURLToPath(new URL('../../packages/ui/src/index.ts', import.meta.url))
    }
  }
});
