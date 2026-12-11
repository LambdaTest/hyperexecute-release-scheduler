#!/usr/bin/env node
const path = require('node:path');
const {spawnSync} = require('node:child_process');
const mode = process.argv[2] || 'sample';
if (!['sample','control'].includes(mode) || process.argv.length > 3) {
  console.error('Usage: he-release-scheduler [sample|control]');
  process.exit(2);
}
const invocation = spawnSync(process.env.SAMPLE_PYTHON || 'python3', [
  path.join(__dirname,'..','run.py'), '--surface','terminal',
  '--revision',mode === 'control' ? 'after' : 'before',
  '--output-root',path.resolve('evidence')
], {stdio:'inherit'});
if (invocation.error) console.error(invocation.error.message);
process.exit(invocation.status ?? 2);
