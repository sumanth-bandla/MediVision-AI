// src/components/ui/LoadingScreen.tsx
import { motion } from 'framer-motion'

export default function LoadingScreen() {
  return (
    <div className="fixed inset-0 bg-navy-950 flex items-center justify-center z-50">
      <div className="text-center">
        <motion.div
          className="w-20 h-20 mx-auto mb-6 relative"
          animate={{ rotate: 360 }}
          transition={{ duration: 2, repeat: Infinity, ease: 'linear' }}
        >
          <div className="absolute inset-0 rounded-full border-2 border-electric-400/20" />
          <div className="absolute inset-0 rounded-full border-t-2 border-electric-400 spinner" />
          <div className="absolute inset-2 rounded-full border-2 border-cyan-400/20" />
          <div className="absolute inset-2 rounded-full border-b-2 border-cyan-400 spinner" style={{ animationDirection: 'reverse', animationDuration: '1.5s' }} />
        </motion.div>
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.3 }}
        >
          <h2 className="text-xl font-bold gradient-text mb-1">MediVision AI</h2>
          <p className="text-slate-500 text-sm">Initializing platform…</p>
        </motion.div>
      </div>
    </div>
  )
}
