// A point on the bike follows a fixed-step arcade trajectory, y up in metres.
export const dt = 1 / 120
export const terrain = [
  { id: 'Gully',       a: -4,   b: 6,    y: -2.4, end: -2.4 },
  { id: 'Front face',  a: 6,    b: 8.5,  y: -2.4, end: 0 },
  { id: 'Deck',        a: 8.5,  b: 10,   y: 0,    end: 0 },
  { id: 'Downslope',   a: 10,   b: 16.5, y: 0,    end: -2.4 },
  { id: 'Flat',        a: 16.5, b: 25,   y: -2.4, end: -2.4 }
]

export function launch(speed, degrees) {
  const angle = degrees * Math.PI / 180
  return { x: 0, y: 0, vx: speed * Math.cos(angle), vy: speed * Math.sin(angle) }
}

// Sweep the complete step against all finite faces, even at the deck corners.
export function step(body, seconds) {
  const dx = body.vx * seconds
  const dy = body.vy * seconds - 4.905 * seconds * seconds
  let first = null
  for (const face of terrain) {
    const slope = (face.end - face.y) / (face.b - face.a)
    const gap = body.y - face.y - slope * (body.x - face.a)
    const closing = slope * dx - dy
    if (closing <= 0 || gap < 0 || gap > closing) continue
    const fraction = gap / closing
    const x = body.x + dx * fraction
    if (x < face.a || x > face.b || (first && first.fraction <= fraction)) continue
    first = { id: face.id, x, y: body.y + dy * fraction, fraction }
  }
  body.x = first?.x ?? body.x + dx
  body.y = first?.y ?? body.y + dy
  body.vy -= 9.81 * seconds * (first?.fraction ?? 1)
  return first
}

export const physics = {
  dt, maxSteps: 360, step, fork: state => ({ ...state }),
  // The course, gravity and input are constant for the whole flight.
  key: s => [s.x, s.y, s.vx, s.vy].join('|')
}
