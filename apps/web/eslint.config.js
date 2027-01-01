import js from '@eslint/js';
import astro from 'eslint-plugin-astro';
import tseslint from 'typescript-eslint';

export default tseslint.config(
  { ignores: ['dist/', '.astro/', 'public/', 'playwright-report/', 'test-results/'] },
  js.configs.recommended,
  ...tseslint.configs.strict,
  ...astro.configs.recommended,
  {
    rules: {
      // Imported text must always go through Astro's escaping.
      'astro/no-set-html-directive': 'error',
      'no-restricted-properties': [
        'error',
        { property: 'innerHTML', message: 'Use textContent or DOM methods.' },
        { property: 'outerHTML', message: 'Use textContent or DOM methods.' },
      ],
    },
  },
  { files: ['**/*.config.{js,mjs,ts}'], languageOptions: { globals: { process: 'readonly' } } },
  { files: ['public/*.js'], languageOptions: { globals: { document: 'readonly' } } },
);
