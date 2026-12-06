const { spawnBackendPython } = require('./backend-python');

const child = spawnBackendPython(
  ['-m', 'ruff', ...process.argv.slice(2), '--config', '../ruff.toml', '.'],
  { stdio: 'inherit' },
);
child.on('error', (error) => {
  console.error(error.message);
  process.exitCode = 1;
});
child.on('exit', (code) => {
  process.exitCode = code ?? 1;
});
