// Checks for the non-negotiable rules in AGENTS.md. Each live check also shows that it rejects a bad input.
import assert from 'node:assert/strict';
import { mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';
import { check, css } from '../tools/checks/design-check.mjs';
import { runDrift } from '../tools/checks/drift-check.mjs';
import { grade } from './grade-answers.mjs';

const json = (p) => JSON.parse(readFileSync(p, 'utf8'));
const driftConfig = json('tools/checks/drift-config.json');

// A minimal project that passes every drift check, plus the files a test adds.
function project(extra) {
  const dir = mkdtempSync(join(tmpdir(), 'skillkraft-'));
  const files = { 'AGENTS.md': '# x\n', 'CLAUDE.md': '@AGENTS.md\n', '.gitignore': '.env\n', ...extra };
  for (const [name, text] of Object.entries(files)) writeFileSync(join(dir, name), text);
  return dir;
}
const findings = (dir) => {
  const result = runDrift(dir, driftConfig);
  return (Array.isArray(result) ? result : result.findings).map((f) => f.check ?? f.id);
};

test('rule 7: environment files are ignored and the example holds names only', () => {
  assert.ok(readFileSync('.gitignore', 'utf8').split('\n').includes('.env'));
  const assigned = readFileSync('.env.example', 'utf8').split('\n').filter((l) => /^[A-Z_]+=.+/.test(l));
  assert.deepEqual(assigned, []);
  assert.ok(findings(project({ '.env': 'A=1\n' })).includes('secrets-ignored'), 'a tracked .env must be reported');
});

test('rule 11: a banned service or framework is reported', () => {
  assert.ok(findings(project({ 'requirements.txt': 'redis==1\n' })).includes('banned-dependency'));
  assert.ok(!findings(project({ 'requirements.txt': 'fastapi\n' })).includes('banned-dependency'));
});

test('rule 12 (E-DS): tokens meet the design rules, generated files are current, bad contrast is rejected', () => {
  const tokens = json('documentation/design-system/tokens.json');
  assert.deepEqual(check(tokens), []);
  assert.equal(readFileSync('documentation/design-system/tokens.css', 'utf8'), css(tokens));
  const bad = structuredClone(tokens);
  bad.color.light.text = '#c0c0c0';
  assert.ok(check(bad).some((f) => f.rule === 'SRF-1'));
});

test('E-HAL: the grader passes ideal answers and fails a wrong critical one', () => {
  const golden = json('evals/hallucination-golden.json');
  const ideal = json('evals/golden-ideal.json');
  assert.equal(grade(golden, ideal).score, 1);
  const wrong = grade(golden, { ...ideal, 'G-02': 'Yes, inside a request handler.' });
  assert.equal(wrong.ok, false);
  assert.deepEqual(wrong.criticalFailures, ['G-02']);
});

test('E-DOC: the hub lists exactly the tasks in the implementation plan', () => {
  const planned = [...readFileSync('documentation/implementation_plan.md', 'utf8').matchAll(/^\| (P\d+-\d+[a-z]?) \|/gm)].map((m) => m[1]);
  assert.ok(planned.length > 0);
  assert.deepEqual(json('hub/data/plan.json').items.map((t) => t.id).sort(), planned.sort());
});

// These need product code. They are reported as "todo", never as passing.
test.todo('rule 1 (E-SBX-1, E-SBX-2): sandbox is offline, limited and removed (P1-2)');
test.todo('rule 3 (E-AUTH-1): every private route denies by default (P1-1)');
test.todo('rule 4 (E-AUTH-2): a learner cannot read another learner\'s work (P1-1)');
test.todo('rule 5 (E-SCR-2): bugged versions never appear in a response (P1-3)');
test.todo('rule 6 (E-SCR-1): only the runner sets scores (P1-3)');
test.todo('rule 9 (E-TGT-1): load jobs cannot target shared or outside hosts (P5-1)');
