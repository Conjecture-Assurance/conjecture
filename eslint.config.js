// Linting the console's front end (ADR 0001). The ES modules under js/lib, js/views and js/main.js
// are held to the full rules; the classic scripts still being moved are checked for errors only.
import js from '@eslint/js';
import globals from 'globals';

const CONSOLE = 'src/conjecture_behaviour_runner/static/console/js';

export default [
  {
    files: [`${CONSOLE}/main.js`, `${CONSOLE}/lib/**/*.js`, `${CONSOLE}/views/**/*.js`],
    ...js.configs.recommended,
    languageOptions: { ecmaVersion: 2022, sourceType: 'module', globals: globals.browser },
    rules: {
      ...js.configs.recommended.rules,
      'no-unused-vars': ['error', { caughtErrors: 'none' }],
      'eqeqeq': ['error', 'always'],
      'no-var': 'error',
      'prefer-const': 'error',
    },
  },
  {
    files: [`${CONSOLE}/boot.js`, `${CONSOLE}/shell.js`, `${CONSOLE}/legacy.js`, `${CONSOLE}/assurance.js`],
    languageOptions: { ecmaVersion: 2022, sourceType: 'script', globals: globals.browser },
    rules: {},
  },
];
