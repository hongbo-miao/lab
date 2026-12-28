// https://semantic-release.gitbook.io/semantic-release/usage/configuration

export default {
  branches: ['main'],
  plugins: [
    '@semantic-release/commit-analyzer',
    [
      '@semantic-release/release-notes-generator',
      // List bug fixes last, so they are what gets cut when the notes are too long
      { writerOpts: { commitGroupsSort: (a, b) => b.title.localeCompare(a.title) } },
    ],
    [
      '@semantic-release/github',
      {
        // GitHub rejects release notes over 125,000 characters
        releaseBodyTemplate: '<%= nextRelease.notes.slice(0, 125000) %>',
        releasedLabels: false,
        successCommentCondition: false,
      },
    ],
  ],
};
