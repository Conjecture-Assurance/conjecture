// How the console writes values for a reader.

/**
 * snake_case to a sentence: "confirmed_weakness" -> "Confirmed weakness".
 * @param {unknown} id
 * @returns {string}
 */
export function humanize(id) {
  const t = String(id || '').replace(/_/g, ' ').trim();
  return t ? t[0].toUpperCase() + t.slice(1) : '';
}

/**
 * A timestamp as "Dec 9, 14:05"; says so when none was supplied.
 * @param {string | null | undefined} iso
 * @returns {string}
 */
export function when(iso) {
  if (!iso) return 'Not supplied';
  const d = new Date(iso);
  return isNaN(d.getTime()) ? String(iso)
    : d.toLocaleString('en-US', { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit', hour12: false });
}
