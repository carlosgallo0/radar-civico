import { defineConfig } from 'astro/config';

export default defineConfig({
  output: 'static',
  build: { inlineStylesheets: 'always' },
  vite: {
    // A página ainda é uma só: fontes e script vão dentro dela e ela abre de uma vez.
    build: { assetsInlineLimit: 200_000 },
  },
});
