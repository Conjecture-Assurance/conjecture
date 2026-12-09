// Building markup safely (ADR 0001). `html` escapes every value it is given unless the value was
// itself built by `html` (or marked with `trusted`), so server text can never become markup.

const SAFE = Symbol('safe-html');

/** @typedef {{ [SAFE]: true, value: string, toString(): string }} SafeHtml */

/**
 * @param {string} s
 * @returns {SafeHtml}
 */
export function trusted(s) {
  return { [SAFE]: true, value: s, toString() { return s; } };
}

/** @param {unknown} s @returns {string} */
export function escapeHtml(s) {
  return String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

/** @param {unknown} v @returns {string} */
function part(v) {
  if (v === null || v === undefined || v === false) return '';
  if (Array.isArray(v)) return v.map(part).join('');
  if (typeof v === 'object' && SAFE in v) return /** @type {SafeHtml} */ (v).value;
  return escapeHtml(v);
}

/**
 * Tagged template: html`<td>${text}</td>`. Arrays are joined; null, undefined and false are empty.
 * @param {TemplateStringsArray} strings
 * @param {...unknown} values
 * @returns {SafeHtml}
 */
export function html(strings, ...values) {
  let out = strings[0];
  values.forEach((v, i) => { out += part(v) + strings[i + 1]; });
  return trusted(out);
}
