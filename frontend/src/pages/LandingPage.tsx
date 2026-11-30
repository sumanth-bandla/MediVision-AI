// src/pages/LandingPage.tsx
import { Link } from 'react-router-dom'
import { motion } from 'framer-motion'
import { Brain, Shield, Zap, BarChart3, ArrowRight, FlaskConical, Eye, Database, AlertTriangle } from 'lucide-react'

const FEATURES = [
  { icon: Brain, title: 'Three AI Architectures', desc: 'Compare ResNet50, VGG16, and Custom CNN on real medical imaging data', color: 'from-blue-500 to-cyan-500' },
  { icon: Eye, title: 'Grad-CAM Explainability', desc: 'Visual heatmaps reveal which regions of an image influenced the AI decision', color: 'from-purple-500 to-pink-500' },
  { icon: BarChart3, title: 'Model Comparison Lab', desc: 'Accuracy, F1-score, ROC-AUC, confusion matrices — side by side', color: 'from-emerald-500 to-teal-500' },
  { icon: Database, title: 'Dual Dataset Support', desc: 'Brain Tumor MRI (4-class) and HAM10000 Skin Lesion (7-class) datasets', color: 'from-orange-500 to-amber-500' },
  { icon: FlaskConical, title: 'Imbalance Research', desc: 'Weighted sampling, focal loss, and augmentation experiments documented', color: 'from-red-500 to-rose-500' },
  { icon: Shield, title: 'Secure & Private', desc: 'Row-Level Security ensures your analysis history is only visible to you', color: 'from-indigo-500 to-violet-500' },
]

const MODELS = [
  { name: 'ResNet50', params: '25.6M', approach: 'Transfer Learning + Fine-tuning', badge: 'Pretrained' },
  { name: 'VGG16', params: '138M', approach: 'Pretrained Backbone + Custom Head', badge: 'Pretrained' },
  { name: 'Custom CNN', params: '~2M', approach: 'Designed from scratch for this task', badge: 'Custom' },
]

const fadeUp = { hidden: { opacity: 0, y: 24 }, visible: { opacity: 1, y: 0 } }

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-navy-950 overflow-x-hidden">
      {/* Nav */}
      <nav className="fixed top-0 left-0 right-0 z-50 h-16 flex items-center justify-between px-6 lg:px-12 border-b border-white/5 bg-navy-950/80 backdrop-blur-md">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-electric-400 to-cyan-500 flex items-center justify-center shadow-glow">
            <Brain size={16} className="text-white" />
          </div>
          <span className="font-bold text-slate-100">MediVision AI</span>
        </div>
        <div className="flex items-center gap-3">
          <Link to="/login" className="btn-secondary text-sm py-2 px-4">Sign In</Link>
          <Link to="/register" className="btn-primary text-sm py-2 px-4">Get Started</Link>
        </div>
      </nav>

      {/* Hero */}
      <section className="pt-32 pb-24 px-6 lg:px-12 relative overflow-hidden">
        {/* Background elements */}
        <div className="absolute top-20 right-10 w-96 h-96 bg-electric-400/5 rounded-full blur-3xl" />
        <div className="absolute bottom-10 left-10 w-72 h-72 bg-cyan-500/5 rounded-full blur-3xl" />

        <div className="max-w-5xl mx-auto text-center relative">
          <motion.div variants={fadeUp} initial="hidden" animate="visible" transition={{ duration: 0.5 }}>
            <div className="inline-flex items-center gap-2 px-4 py-2 glass-card text-sm text-electric-300 mb-8">
              <Zap size={14} className="text-electric-400" />
              AI-Powered Medical Image Research Platform
              <span className="badge badge-yellow ml-2">Research Only</span>
            </div>
          </motion.div>

          <motion.h1
            className="text-5xl lg:text-7xl font-bold text-slate-100 leading-tight mb-6"
            variants={fadeUp} initial="hidden" animate="visible" transition={{ duration: 0.5, delay: 0.1 }}
          >
            Deep Learning for<br />
            <span className="gradient-text">Medical Imaging</span>
          </motion.h1>

          <motion.p
            className="text-xl text-slate-400 max-w-2xl mx-auto mb-10 leading-relaxed"
            variants={fadeUp} initial="hidden" animate="visible" transition={{ duration: 0.5, delay: 0.2 }}
          >
            Compare ResNet50, VGG16, and Custom CNNs on real brain tumor MRI and skin lesion datasets.
            Visualize predictions with Grad-CAM explainability.
          </motion.p>

          <motion.div
            className="flex flex-col sm:flex-row gap-4 justify-center"
            variants={fadeUp} initial="hidden" animate="visible" transition={{ duration: 0.5, delay: 0.3 }}
          >
            <Link to="/register" className="btn-primary text-lg px-8 py-4 inline-flex items-center gap-2">
              Start Analyzing <ArrowRight size={20} />
            </Link>
            <Link to="/login" className="btn-secondary text-lg px-8 py-4">
              Sign In
            </Link>
          </motion.div>
        </div>

        {/* Hero visual */}
        <motion.div
          className="max-w-4xl mx-auto mt-20 glass-card p-1 shadow-glow-lg"
          initial={{ opacity: 0, scale: 0.95 }} animate={{ opacity: 1, scale: 1 }} transition={{ delay: 0.5, duration: 0.6 }}
        >
          <div className="bg-navy-900 rounded-xl p-6 relative overflow-hidden">
            <div className="scan-line top-0" />
            <div className="grid grid-cols-3 gap-4 mb-6">
              {MODELS.map((m) => (
                <div key={m.name} className="glass-card p-4 text-center">
                  <div className={`badge mb-2 ${m.badge === 'Custom' ? 'badge-green' : 'badge-blue'} mx-auto`}>{m.badge}</div>
                  <p className="font-bold text-slate-100">{m.name}</p>
                  <p className="text-xs text-slate-500 mt-1">{m.params} params</p>
                </div>
              ))}
            </div>
            <div className="glass-card p-4">
              <div className="flex items-center gap-2 mb-3">
                <div className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
                <span className="text-sm text-slate-400 font-mono">Analysis Complete — Brain Tumor MRI</span>
              </div>
              <div className="grid grid-cols-4 gap-3">
                {[
                  { label: 'Glioma', pct: 89 },
                  { label: 'Meningioma', pct: 7 },
                  { label: 'No Tumor', pct: 3 },
                  { label: 'Pituitary', pct: 1 },
                ].map(({ label, pct }) => (
                  <div key={label}>
                    <div className="flex justify-between text-xs mb-1">
                      <span className="text-slate-400">{label}</span>
                      <span className="text-electric-300 font-mono">{pct}%</span>
                    </div>
                    <div className="h-1.5 bg-white/5 rounded-full overflow-hidden">
                      <motion.div
                        className="progress-bar h-full"
                        initial={{ width: 0 }}
                        animate={{ width: `${pct}%` }}
                        transition={{ delay: 0.8, duration: 0.8 }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </motion.div>
      </section>

      {/* Disclaimer */}
      <section className="px-6 lg:px-12 py-6">
        <div className="max-w-5xl mx-auto">
          <div className="glass-card p-4 border-amber-500/30 bg-amber-500/5 flex items-start gap-3">
            <AlertTriangle size={18} className="text-amber-400 mt-0.5 flex-shrink-0" />
            <p className="text-sm text-amber-200/80">
              <strong className="text-amber-300">Research & Education Only.</strong>{' '}
              MediVision AI is NOT a clinically validated diagnostic system. Predictions from this platform must not be
              used for medical diagnosis, treatment decisions, or as a substitute for a qualified healthcare professional.
              Always consult a licensed physician.
            </p>
          </div>
        </div>
      </section>

      {/* Features */}
      <section className="px-6 lg:px-12 py-24">
        <div className="max-w-5xl mx-auto">
          <motion.div
            className="text-center mb-16"
            initial={{ opacity: 0, y: 20 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true }}
          >
            <h2 className="text-4xl font-bold text-slate-100 mb-4">Platform Features</h2>
            <p className="text-slate-400 text-lg">Everything you need for medical AI research</p>
          </motion.div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {FEATURES.map((f, i) => (
              <motion.div
                key={f.title}
                className="glass-card-hover p-6"
                initial={{ opacity: 0, y: 24 }} whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }} transition={{ delay: i * 0.1 }}
              >
                <div className={`w-10 h-10 rounded-xl bg-gradient-to-br ${f.color} flex items-center justify-center mb-4 opacity-90`}>
                  <f.icon size={20} className="text-white" />
                </div>
                <h3 className="font-semibold text-slate-100 mb-2">{f.title}</h3>
                <p className="text-sm text-slate-400 leading-relaxed">{f.desc}</p>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="px-6 lg:px-12 py-24">
        <div className="max-w-2xl mx-auto text-center">
          <motion.div initial={{ opacity: 0, y: 20 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true }}>
            <h2 className="text-4xl font-bold text-slate-100 mb-4">Ready to Explore?</h2>
            <p className="text-slate-400 mb-8">Create a free research account and start analyzing medical images.</p>
            <Link to="/register" className="btn-primary text-lg px-8 py-4 inline-flex items-center gap-2">
              Create Research Account <ArrowRight size={20} />
            </Link>
          </motion.div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-white/5 px-6 lg:px-12 py-8">
        <div className="max-w-5xl mx-auto flex flex-col md:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            <Brain size={16} className="text-electric-400" />
            <span className="text-sm text-slate-500">MediVision AI — Research Platform</span>
          </div>
          <p className="text-sm text-slate-600">
            © {new Date().getFullYear()} MediVision AI · Educational & Research Use Only · Not for clinical use
          </p>
        </div>
      </footer>
    </div>
  )
}
