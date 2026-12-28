// https://stylelint.io/user-guide/configure

/**
 * @type {import("stylelint").Config}
 */
export default {
  extends: [
    'stylelint-config-standard',
    'stylelint-config-recess-order',
    'stylelint-prettier/recommended', // Make sure this is last
  ],
  plugins: ['stylelint-high-performance-animation'],
  rules: {
    'plugin/no-low-performance-animation-properties': [true, { ignoreProperties: ['color'] }],
  },
  ignoreFiles: ['web/app/src/shared/styles/shadcn.css'],
};
