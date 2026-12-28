import assert from 'node:assert/strict';
import { test } from 'node:test';

import { decideRefund } from '../src/refund.mjs';

test('a refund never exceeds what was paid', () => {
  assert.equal(decideRefund({ paid: 50, asked: 60 }).ok, false);
  assert.equal(decideRefund({ paid: 50, asked: 50 }).ok, true);
});
