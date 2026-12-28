import assert from 'node:assert/strict';
import { test } from 'node:test';

import { decideRefund } from '../src/refund.mjs';

test('a refund above the limit waits for a person', () => {
  assert.deepEqual(decideRefund({ paid: 500, asked: 400 }), { ok: false, reason: 'needs approval' });
  assert.equal(decideRefund({ paid: 500, asked: 400, approvedBy: 'A. Person' }).ok, true);
});
