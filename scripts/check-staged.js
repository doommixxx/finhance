const { execFileSync } = require('node:child_process');

function changedFiles(...args) {
  return execFileSync('git', ['diff', '--name-only', '-z', ...args], {
    encoding: 'utf8',
  })
    .split('\0')
    .filter(Boolean);
}

const staged = new Set(changedFiles('--cached'));
const partiallyStaged = changedFiles().filter((file) => staged.has(file));

if (partiallyStaged.length) {
  console.error(
    'The hook checks working files. Reconcile staged and unstaged changes before committing:\n' +
      partiallyStaged.join('\n'),
  );
  process.exitCode = 1;
}
