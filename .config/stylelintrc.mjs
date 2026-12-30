// https://stylelint.io/user-guide/configure

/**
 * @type {import("stylelint").Config}
 */
export default {
  extends: [
    'stylelint-config-standard',
    'stylelint-config-recess-order',
    'stylelint-config-html/svelte',
  ],
  plugins: ['stylelint-high-performance-animation'],
  rules: {
    'selector-pseudo-class-no-unknown': [true, { ignorePseudoClasses: ['global'] }],
    'plugin/no-low-performance-animation-properties': [true, { ignoreProperties: ['color'] }],
  },
  ignoreFiles: ['../web/app/src/lib/styles/tailwind.css'],
};
