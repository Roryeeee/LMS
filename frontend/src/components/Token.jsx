import { useId } from 'react'

/** Silver token: SVG coin with ring text and a large serif numeral. */
export default function Token({ number = '1', ring = 'ICHANGU NARAYAN · LIBRARY · BORROWED · RETURNED ·', label = 'NO.', size = 240 }) {
  const id = useId().replace(/:/g, '')
  const n = String(number)
  const fs = n.length <= 2 ? 64 : n.length === 3 ? 50 : n.length <= 5 ? 36 : 28
  return (
    <svg className="token" viewBox="0 0 200 200" style={{ '--size': `${size}px` }} role="img" aria-label={`${label} ${n}`}>
      <defs>
        <radialGradient id={`face${id}`} cx="38%" cy="32%" r="80%">
          <stop offset="0" stopColor="#ffffff" /><stop offset=".35" stopColor="#e3e3e0" />
          <stop offset=".7" stopColor="#a7a7a3" /><stop offset="1" stopColor="#d6d6d3" />
        </radialGradient>
        <linearGradient id={`rim${id}`} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#f6f6f4" /><stop offset=".5" stopColor="#8e8e8a" /><stop offset="1" stopColor="#e8e8e5" />
        </linearGradient>
        <radialGradient id={`inner${id}`} cx="40%" cy="30%" r="85%">
          <stop offset="0" stopColor="#f4f4f2" /><stop offset="1" stopColor="#b9b9b5" />
        </radialGradient>
        <path id={`ring${id}`} d="M100,100 m-73,0 a73,73 0 1,1 146,0 a73,73 0 1,1 -146,0" />
      </defs>
      <circle cx="100" cy="100" r="99" fill={`url(#rim${id})`} />
      <circle cx="100" cy="100" r="92" fill={`url(#face${id})`} />
      <circle cx="100" cy="100" r="86" fill="none" stroke="#8d8d89" strokeWidth="2.4" strokeDasharray="0.1 6.2" strokeLinecap="round" />
      <text fill="#77776f" fontSize="11.5" letterSpacing="2">
        <textPath href={`#ring${id}`} textLength="452" lengthAdjust="spacing">{ring}</textPath>
      </text>
      <circle cx="100" cy="100" r="58" fill={`url(#inner${id})`} stroke="#9b9b97" strokeWidth="1.2" />
      <text x="100" y="76" textAnchor="middle" fontSize="9" letterSpacing="1.5" fill="#6f6f69">{label}</text>
      <text x="100.8" y={106 + fs / 3 + 0.8} textAnchor="middle" fontSize={fs} fill="#ffffff" opacity=".9">{n}</text>
      <text x="100" y={106 + fs / 3} textAnchor="middle" fontSize={fs} fill="#7c7c76">{n}</text>
    </svg>
  )
}
