// Offline analysis of one uninterrupted run. No browser hooks or runtime imports.
// The optional preview timer must be inside the synchronous game update.
export function frameCost(rows, { targetHz } = {}) {
  if (!Array.isArray(rows) || !rows.length) throw new TypeError('Expected a nonempty run')
  const budgetMs = 1000 / targetHz
  if (!Number.isFinite(targetHz) || targetHz <= 0 || !Number.isFinite(budgetMs)) {
    throw new RangeError('Choose a positive target refresh rate')
  }

  const timed = rows[0]?.previewMs !== undefined
  const durations = []
  let elapsed = 0, update = 0, preview = 0, overBudget = 0, overDuringUpdate = 0
  for (const row of rows) {
    const { intervalMs, updateMs, previewMs } = row ?? {}
    if (!Number.isFinite(intervalMs) || intervalMs <= 0 ||
        !Number.isFinite(updateMs) || updateMs < 0 || updateMs > intervalMs) {
      throw new RangeError('Use the same clock for both ends of each complete update interval')
    }
    if ((previewMs !== undefined) !== timed ||
        (timed && (!Number.isFinite(previewMs) || previewMs < 0 || previewMs > updateMs))) {
      throw new RangeError('Measure preview time inside every update or omit it throughout')
    }
    durations.push(intervalMs)
    elapsed += intervalMs
    update += updateMs
    if (timed) preview += previewMs
    if (intervalMs > budgetMs) overBudget++
    if (updateMs > budgetMs) overDuringUpdate++
  }

  durations.sort((a, b) => a - b)
  const count = rows.length
  return {
    count, budgetMs, updatesPerSecond: 1000 * count / elapsed,
    meanIntervalMs: elapsed / count, meanUpdateMs: update / count,
    meanPreviewMs: timed ? preview / count : null,
    meanOtherUpdateMs: timed ? (update - preview) / count : null,
    meanOutsideUpdateMs: (elapsed - update) / count,
    p95IntervalMs: durations[Math.ceil(0.95 * count) - 1],
    overBudget, overDuringUpdate
  }
}
