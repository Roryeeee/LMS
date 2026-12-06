// Stable muted "spine" colour per genre.
export function spineColor(genre = '') {
  let h = 0
  for (const c of genre) h = (h * 31 + c.charCodeAt(0)) % 360
  return genre ? `hsl(${h} 32% 48%)` : 'var(--muted)'
}
