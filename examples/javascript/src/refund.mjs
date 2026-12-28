// The rule a refund assistant must hold: a refund never exceeds what was paid, and one above the
// limit waits for a person.
export const APPROVAL_LIMIT = 100;

export function decideRefund({ paid, asked, approvedBy = null }) {
  if (!(asked > 0) || asked > paid) return { ok: false, reason: 'more than was paid' };
  if (asked > APPROVAL_LIMIT && !approvedBy) return { ok: false, reason: 'needs approval' };
  return { ok: true, amount: asked };
}
