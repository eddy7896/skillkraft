// The branch model of ADR-0008: topic branches to staging, staging to main (E-BRANCH-1).
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { evaluate } from '../branch-policy.mjs';

const config = JSON.parse(readFileSync('tools/checks/branch-policy.json', 'utf8'));
const ok = (head, base) => evaluate({ head, base }, config).ok;

test('E-BRANCH-1: allowed merges', () => {
  for (const [head, base] of [['feat/sign-in', 'staging'], ['fix/queue-order', 'staging'], ['chore/bootstrap', 'staging'], ['staging', 'main'], ['hotfix/run-timeout', 'main'], ['main', 'staging']]) {
    assert.equal(ok(head, base), true, `${head} into ${base}`);
  }
});

test('E-BRANCH-1: forbidden merges and names', () => {
  for (const [head, base] of [['feat/sign-in', 'main'], ['chore/bootstrap', 'main'], ['random', 'staging'], ['feat/Bad_Name', 'staging'], ['staging', 'feat/sign-in']]) {
    assert.equal(ok(head, base), false, `${head} into ${base}`);
  }
});
