module.exports = {
  ci: {
    collect: {
      staticDistDir: './dist',
      // The default is /index.html, which the router shows as "Not Found"
      url: ['http://localhost/'],
    },
    assert: {
      preset: 'lighthouse:recommended',
      assertions: {
        'errors-in-console': 'warn',
        'unused-javascript': 'warn',
      },
    },
    upload: {
      target: 'temporary-public-storage',
    },
  },
};
