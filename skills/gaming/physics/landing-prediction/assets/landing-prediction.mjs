// One instance per independently simulated actor. No renderer or game globals.
export function createLandingPreview({ dt, maxSteps, fork, step, key, now = () => performance.now() }) {
  if (!Number.isSafeInteger(maxSteps) || maxSteps <= 0 ||
      !Number.isFinite(dt) || dt <= 0 || !Number.isFinite(dt * maxSteps) ||
      [fork, step, now].some(fn => typeof fn !== 'function') ||
      (key !== undefined && typeof key !== 'function')) {
    throw new TypeError('Expected dt in seconds, a positive step limit and synchronous callbacks')
  }

  // Store values, never references to mutable physics state.
  function signature(state) {
    const value = key(state)
    if (typeof value !== 'string' || !value) throw new TypeError('Expected a nonempty state key')
    return value
  }

  let path
  function clear() { path = undefined }

  function sample(live, { tick, budgetMs = Infinity, maxWork = maxSteps }) {
    if (!Number.isSafeInteger(tick) || tick < 0 ||
        typeof budgetMs !== 'number' || !(budgetMs >= 0) ||
        !Number.isSafeInteger(maxWork) || maxWork < 0) {
      throw new RangeError('Invalid tick, budgetMs or maxWork')
    }
    const empty = (status, work, reused) => ({ status, work, reused, contact: null, seconds: null })
    if (budgetMs === 0 || maxWork === 0) return empty('pending', 0, false)
    const deadline = budgetMs === Infinity ? Infinity : now() + budgetMs
    const offset = path ? tick - path.tick : -1
    const match = Boolean(path && offset >= 0 && offset < path.keys.length &&
      path.keys[offset] === signature(live))
    // Invalidate on error too. Publish a path only after a successful read.
    let flight = match ? path : undefined
    clear()
    if (!flight) {
      if (deadline !== Infinity && now() >= deadline) return empty('pending', 0, false)
      const copy = fork(live)
      if (!copy || copy === live || typeof copy !== 'object' || typeof copy.then === 'function') {
        throw new TypeError('fork must return an independent simulation object')
      }
      flight = { copy, tick, steps: 0, keys: key ? [signature(copy)] : [], hit: null }
    }

    let work = 0
    while (!flight.hit && flight.steps < maxSteps && work < maxWork) {
      if (deadline !== Infinity && now() >= deadline) break
      const event = step(flight.copy, dt)
      work++
      flight.steps++
      if (event == null) {
        if (key) flight.keys.push(signature(flight.copy))
        continue
      }
      const { id, fraction = 1 } = event
      if (typeof id !== 'string' || !id || !Number.isFinite(fraction) || fraction < 0 || fraction > 1) {
        throw new TypeError('Expected a surface id and an optional fraction in [0, 1]')
      }
      // Return only detached scalar values, even when the host pools its contacts.
      const hit = { id, fraction }
      for (const axis of ['x', 'y', 'z']) {
        if (event[axis] === undefined) continue
        if (!Number.isFinite(event[axis])) throw new TypeError('Invalid contact coordinate')
        hit[axis] = event[axis]
      }
      flight.hit = Object.freeze(hit)
      flight.copy = undefined
    }

    if (!flight.hit && flight.steps === maxSteps) return empty('horizon', work, match)
    if (key) path = flight
    if (!flight.hit) return empty('pending', work, match)
    const remaining = flight.steps - (tick - flight.tick)
    return {
      status: 'hit', work, reused: match, contact: flight.hit,
      seconds: (remaining - 1 + flight.hit.fraction) * dt
    }
  }
  return { sample, clear }
}

// Optional CPU allowance. Feed it measurements from the current setup.
// Include all outstanding CPU work and a safety margin in reserveMs.
export function previewBudget({ hz, elapsedMs, reserveMs, capMs }) {
  if (!Number.isFinite(hz) || hz <= 0 ||
      ![elapsedMs, reserveMs, capMs].every(n => Number.isFinite(n) && n >= 0)) {
    throw new RangeError('Expected a positive target rate and nonnegative times')
  }
  return Math.max(0, Math.min(capMs, 1000 / hz - elapsedMs - reserveMs))
}
