const number = String.raw`(-?(?:\d+(?:\.\d+)?|\.\d+))`
const interval = new RegExp(`^${number}\\s*(?:[-–—]|to)\\s*${number}$`, 'i')
const limit = new RegExp(`^(below|above|less than|greater than|[<>]=?|[≤≥])\\s*${number}$`, 'i')

export function rangeScale(value, reference) {
  if (typeof value !== 'number' || !Number.isFinite(value)) return null
  const text = (reference || '').trim().replace(/\s*\([^0-9()]*\)$/, '')
    .replace(/(\d),(?=\d{3}\b)/g, '$1')
  const pair = text.match(interval)
  const single = text.match(limit)
  if (!pair && !single) return null
  const upper = single && /^(below|less than|<|≤)/i.test(single[1])
  const low = pair ? Number(pair[1]) : upper ? null : Number(single[2])
  const high = pair ? Number(pair[2]) : upper ? Number(single[2]) : null
  if (pair && high <= low) return null
  const span = pair ? high - low : Math.max(Math.abs(Number(single[2])) * .5, Math.abs(value - Number(single[2]))) || 1
  const left = Math.min(value, low ?? high - span)
  const right = Math.max(value, high ?? low + span)
  const pad = (right - left) * .22
  const position = n => 100 * (n - left + pad) / (right - left + 2 * pad)
  if (!Number.isFinite(position(value))) return null
  return {point: position(value), start: low === null ? 0 : position(low),
    end: high === null ? 100 : position(high), low, high}
}
