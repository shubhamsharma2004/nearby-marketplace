export interface ParsedRequest {
  what: string
  /** A place named in the request itself, as in "cafes in Shibuya". */
  where: string | null
  nearMe: boolean
}

const NEAR_ME =
  /\b(?:near ?by|near (?:me|here)|around (?:me|here)|close to me|close by|(?:nearest|closest)(?: to me)?)\b/gi
const PLACE = /^(.*?)\s*\b(?:near|in|around|at|close to)\s+(.+)$/i

/** Splits "pharmacies near Connaught Place" into what is wanted and where. */
export function parseRequest(text: string): ParsedRequest {
  const withoutNearMe = text.replace(NEAR_ME, ' ')
  const nearMe = withoutNearMe !== text
  const clean = withoutNearMe.replace(/[?.!,]+\s*$/, '').replace(/\s+/g, ' ').trim()
  const match = PLACE.exec(clean)
  return match
    ? { what: match[1]!.trim(), where: match[2]!.trim(), nearMe }
    : { what: clean, where: null, nearMe }
}
