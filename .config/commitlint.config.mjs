// https://commitlint.js.org/reference/configuration.html

export default {
  extends: ['@commitlint/config-conventional'],
  // Check merge and revert commits too
  defaultIgnores: false,
  rules: {
    'body-max-line-length': [0],
    'footer-max-line-length': [0],
    'header-max-length': [0],
  },
};
