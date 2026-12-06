import { createContext, useCallback, useContext, useRef, useState } from 'react'
import { AnimatePresence, motion } from 'motion/react'
import { EASE } from '../motion'

const Ctx = createContext(() => {})
export const useToast = () => useContext(Ctx)

export function ToastProvider({ children }) {
  const [t, setT] = useState(null)
  const timer = useRef()
  const show = useCallback((text, error = false) => {
    setT({ text, error, id: Date.now() })
    clearTimeout(timer.current)
    timer.current = setTimeout(() => setT(null), 5000)
  }, [])
  return (
    <Ctx.Provider value={show}>
      {children}
      <div aria-live="polite">
        <AnimatePresence>
          {t && (
            <motion.div key={t.id} className={`toast${t.error ? ' error' : ''}`} role="status"
              initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: 12 }} transition={{ duration: 0.4, ease: EASE }}>
              <span className="mono">{t.error ? 'Not done' : 'Done'}</span>{t.text}
            </motion.div>)}
        </AnimatePresence>
      </div>
    </Ctx.Provider>
  )
}
