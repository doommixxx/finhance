import next from '@next/eslint-plugin-next';
import globals from 'globals';
import reactHooks from 'eslint-plugin-react-hooks';
import tseslint from 'typescript-eslint';

export default [
  { ignores: ['.next/**', '.next-dev/**', 'next-env.d.ts', 'coverage/**'] },
  {
    files: ['**/*.{js,mjs,ts,tsx}'],
    linterOptions: { reportUnusedDisableDirectives: 'error' },
    rules: {
      'no-unreachable': 'error',
      'no-dupe-keys': 'error',
      'no-debugger': 'error',
    },
  },
  {
    files: ['scripts/**/*.js', '*.mjs'],
    languageOptions: { globals: globals.node },
    rules: { 'no-undef': 'error', 'no-unused-vars': 'error' },
  },
  { plugins: { '@next/next': next } },
  {
    files: ['app/**/*.{ts,tsx}'],
    rules: next.configs.recommended.rules,
  },
  {
    files: ['**/*.{ts,tsx}'],
    languageOptions: { parser: tseslint.parser },
    plugins: {
      '@typescript-eslint': tseslint.plugin,
      'react-hooks': reactHooks,
    },
    rules: {
      '@typescript-eslint/no-unused-vars': [
        'error',
        { args: 'none', caughtErrors: 'none' },
      ],
      'react-hooks/rules-of-hooks': 'error',
    },
  },
];
