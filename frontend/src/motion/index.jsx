import { useEffect, useRef, useState } from 'react'
import {
  animate, motion, useInView, useMotionValue, useReducedMotion, useScroll, useSpring, useTransform,
} from 'motion/react'

export const EASE = [0.22, 1, 0.36, 1]

/** Fade + rise when scrolled into view (once). */
export function Reveal({ as = 'div', delay = 0, y = 16, children, ...rest }) {
  const M = motion[as] ?? motion.div
  return (
    <M initial={{ opacity: 0, y }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true, margin: '-60px' }}
      transition={{ duration: 0.7, ease: EASE, delay }} {...rest}>
      {children}
    </M>
  )
}

export const staggerParent = { hidden: {}, show: { transition: { staggerChildren: 0.05, delayChildren: 0.05 } } }
export const staggerChild = { hidden: { opacity: 0, y: 14 }, show: { opacity: 1, y: 0, transition: { duration: 0.6, ease: EASE } } }

export function Stagger({ as = 'div', children, ...rest }) {
  const M = motion[as] ?? motion.div
  return <M variants={staggerParent} initial="hidden" whileInView="show" viewport={{ once: true, margin: '-40px' }} {...rest}>{children}</M>
}

/** Words rise out of a mask, one after another. */
export function SplitText({ text, delay = 0.1 }) {
  const words = String(text).split(' ')
  return (
    <span>
      <span className="sr-only">{text}</span>
      {words.map((w, i) => (
        <span className="split-word" key={i} aria-hidden="true">
          <motion.span initial={{ y: '110%' }} animate={{ y: '0%' }}
            transition={{ duration: 0.9, ease: EASE, delay: delay + i * 0.06 }}>
            {w}{i < words.length - 1 ? ' ' : ''}
          </motion.span>
        </span>
      ))}
    </span>
  )
}

/** Counts up to a number the first time it is visible. Non-numbers render as-is. */
export function CountUp({ value, format = (v) => Math.round(v).toLocaleString() }) {
  const ref = useRef(null)
  const inView = useInView(ref, { once: true })
  const reduce = useReducedMotion()
  const numeric = typeof value === 'number' && Number.isFinite(value)
  const [shown, setShown] = useState(numeric ? format(0) : value)
  useEffect(() => {
    if (!numeric) { setShown(value); return }
    if (!inView) return
    if (reduce) { setShown(format(value)); return }
    const c = animate(0, value, { duration: 1.2, ease: EASE, onUpdate: (v) => setShown(format(v)) })
    return () => c.stop()
  }, [value, inView, numeric, reduce]) // eslint-disable-line react-hooks/exhaustive-deps
  return <span ref={ref}>{shown}</span>
}

/** Spring tilt toward the pointer. */
export function Tilt({ children, max = 14, className, style }) {
  const x = useMotionValue(0)
  const y = useMotionValue(0)
  const rx = useSpring(useTransform(y, [-0.5, 0.5], [max, -max]), { stiffness: 150, damping: 15 })
  const ry = useSpring(useTransform(x, [-0.5, 0.5], [-max, max]), { stiffness: 150, damping: 15 })
  const move = (e) => {
    const r = e.currentTarget.getBoundingClientRect()
    x.set((e.clientX - r.left) / r.width - 0.5)
    y.set((e.clientY - r.top) / r.height - 0.5)
  }
  const leave = () => { x.set(0); y.set(0) }
  return (
    <motion.div className={className} onPointerMove={move} onPointerLeave={leave}
      style={{ ...style, rotateX: rx, rotateY: ry, transformPerspective: 900 }}>
      {children}
    </motion.div>
  )
}

/** Gentle idle float plus scroll parallax. */
export function Float({ children, distance = 10, duration = 6, parallax = 40, delay = 0, className, style }) {
  const { scrollY } = useScroll()
  const py = useTransform(scrollY, [0, 800], [0, parallax])
  return (
    <motion.div className={className} style={{ ...style, y: py }}>
      <motion.div animate={{ y: [0, -distance, 0] }} transition={{ duration, repeat: Infinity, ease: 'easeInOut', delay }}>
        {children}
      </motion.div>
    </motion.div>
  )
}
