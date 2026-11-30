// src/pages/DashboardPage.tsx
import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { motion } from 'framer-motion'
import { Brain, Image, FlaskConical, Clock, ArrowRight, TrendingUp, Activity, ScanLine, Eye, Database, FileText } from 'lucide-react'
import { getDashboardStats, getModels } from '../services/api'
import { useAuth } from '../hooks/useAuth'
import { ResponsiveContainer, Tooltip, PieChart, Pie, Cell } from 'recharts'
import { getClassifierLabel } from '../utils/medicalLabels'

const CLASS_COLORS: Record<string, string> = {
  glioma: '#0ea5e9', meningioma: '#a855f7', notumor: '#10b981', pituitary: '#f59e0b',
  nv: '#06b6d4', mel: '#8b5cf6', bkl: '#f97316', bcc: '#ef4444', akiec: '#84cc16', df: '#ec4899', vasc: '#14b8a6'
}

export default function DashboardPage() {
  const { user } = useAuth()
  const { data: stats, isLoading: statsLoading } = useQuery({ queryKey: ['dashboard-stats'], queryFn: () => getDashboardStats().then(r => r.data) })
  const { data: models, isLoading: modelsLoading } = useQuery({ queryKey: ['models'], queryFn: () => getModels().then(r => r.data) })

  const metricsCards = [
    { label: 'Images Analyzed', value: stats?.total_images_analyzed ?? '—', icon: Image, color: 'from-blue-500 to-cyan-500' },
    { label: 'Reports Generated', value: stats?.total_reports_generated ?? '—', icon: FileText, color: 'from-purple-500 to-pink-500' },
    { label: 'Models Available', value: models?.length ?? '—', icon: FlaskConical, color: 'from-emerald-500 to-teal-500' },
  ]

  const distData = stats?.class_distribution
    ? Object.entries(stats.class_distribution).map(([k, v]) => ({ name: k, value: v }))
    : []

  return (
    <div className="p-5 sm:p-6 lg:p-8 space-y-7">
      {/* Welcome */}
      <motion.section
        className="dashboard-hero"
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.45 }}
      >
        <div className="relative z-10 max-w-xl">
          <div className="inline-flex items-center gap-2 rounded-full border border-cyan-300/20 bg-cyan-300/5 px-3 py-1.5 text-xs font-medium text-cyan-200 mb-4">
            <span className="w-1.5 h-1.5 rounded-full bg-cyan-300 animate-pulse" />
            Research workspace
          </div>
          <h1 className="text-3xl sm:text-4xl font-bold text-slate-100 leading-tight">
            Good {new Date().getHours() < 12 ? 'morning' : 'afternoon'},{' '}
            <span className="gradient-text">{user?.full_name?.split(' ')[0] || 'Researcher'}</span>
          </h1>
          <p className="mt-3 text-sm sm:text-base text-slate-400 max-w-lg">
            Analyze medical images, compare validated models, and explore explainable AI results from one workspace.
          </p>
          <div className="mt-6 flex flex-wrap gap-3">
            <Link to="/dashboard/analyze" className="btn-primary flex items-center gap-2">
              <ScanLine size={17} /> Start analysis
            </Link>
            <Link to="/dashboard/models" className="btn-secondary flex items-center gap-2">
              Explore models <ArrowRight size={15} />
            </Link>
          </div>
        </div>
        <div className="hero-visual" aria-hidden="true">
          <div className="hero-orbit hero-orbit-one" />
          <div className="hero-orbit hero-orbit-two" />
          <div className="hero-core"><Brain size={42} /></div>
          <div className="hero-node hero-node-one" />
          <div className="hero-node hero-node-two" />
        </div>
      </motion.section>

      {/* Metrics */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-5">
        {metricsCards.map(({ label, value, icon: Icon, color }, i) => (
          <motion.div
            key={label} className="metric-card"
            initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.08 }}
          >
            <div className="flex items-start justify-between">
              <div>
                <p className="text-sm text-slate-400 mb-1">{label}</p>
                <p className="text-3xl font-bold text-slate-100">{statsLoading || modelsLoading ? '…' : String(value)}</p>
              </div>
              <div className={`w-10 h-10 rounded-xl bg-gradient-to-br ${color} flex items-center justify-center opacity-80`}>
                <Icon size={20} className="text-white" />
              </div>
            </div>
          </motion.div>
        ))}
      </div>

      {/* Feature shortcuts */}
      <section>
        <div className="mb-4 flex items-end justify-between">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.18em] text-cyan-300/70">Workspace</p>
            <h2 className="mt-1 text-lg font-semibold text-slate-100">Continue your research</h2>
          </div>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
          {[
            { title: 'Image analysis', desc: 'Upload and classify an image', icon: ScanLine, to: '/dashboard/analyze', color: 'text-sky-300' },
            { title: 'Explainable AI', desc: 'Review model attention results', icon: Eye, to: '/dashboard/analyze', color: 'text-violet-300' },
            { title: 'Research performance', desc: 'Review results by medical image task', icon: FlaskConical, to: '/dashboard/models', color: 'text-cyan-300' },
            { title: 'Datasets', desc: 'Inspect classes and dataset details', icon: Database, to: '/dashboard/dataset', color: 'text-emerald-300' },
          ].map(({ title, desc, icon: Icon, to, color }, i) => (
            <motion.div
              key={title}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.12 + i * 0.05 }}
            >
              <Link to={to} className="feature-shortcut group">
                <div className={`feature-icon ${color}`}><Icon size={20} /></div>
                <div className="min-w-0">
                  <p className="text-sm font-semibold text-slate-200">{title}</p>
                  <p className="mt-1 text-xs text-slate-500">{desc}</p>
                </div>
                <ArrowRight size={15} className="ml-auto text-slate-600 transition-transform group-hover:translate-x-1 group-hover:text-cyan-300" />
              </Link>
            </motion.div>
          ))}
        </div>
      </section>

      {/* Charts row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Model performance radar */}
        <div className="glass-card p-6">
          <div className="flex items-center gap-2 mb-6">
            <TrendingUp size={18} className="text-electric-400" />
            <h3 className="font-semibold text-slate-100">Research Performance Overview</h3>
          </div>
          {modelsLoading ? (
            <div className="h-56 flex items-center justify-center text-slate-500">Loading…</div>
          ) : models && models.length > 0 ? (
            <div className="space-y-3">
              {models.map((m: { name: string; accuracy: number; f1_score: number; status: string }) => (
                <div key={m.name}>
                  <div className="flex justify-between text-sm mb-1">
                    <span className="text-slate-300">{getClassifierLabel(m.name)}</span>
                    <span className="text-electric-300 font-mono">{m.status === 'ready' ? `${(m.accuracy * 100).toFixed(1)}%` : 'Not yet trained'}</span>
                  </div>
                  <div className="h-2 bg-white/5 rounded-full overflow-hidden">
                    <motion.div
                      className="progress-bar h-full"
                      initial={{ width: 0 }} animate={{ width: m.status === 'ready' ? `${m.accuracy * 100}%` : '0%' }}
                      transition={{ duration: 0.8, delay: 0.2 }}
                    />
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="h-32 flex items-center justify-center text-slate-500 text-sm">
              No model metrics available. Train models first.
            </div>
          )}
        </div>

        {/* Class distribution */}
        <div className="glass-card p-6">
          <div className="flex items-center gap-2 mb-6">
            <Activity size={18} className="text-electric-400" />
            <h3 className="font-semibold text-slate-100">Your Prediction Distribution</h3>
          </div>
          {distData.length > 0 ? (
            <div className="flex items-center gap-6">
              <ResponsiveContainer width={140} height={140}>
                <PieChart>
                  <Pie data={distData} cx="50%" cy="50%" innerRadius={40} outerRadius={65}
                    dataKey="value" paddingAngle={2}>
                    {distData.map((d) => (
                      <Cell key={d.name} fill={CLASS_COLORS[d.name] || '#64748b'} />
                    ))}
                  </Pie>
                  <Tooltip contentStyle={{ background: '#0a1a38', border: '1px solid rgba(255,255,255,0.1)', borderRadius: 8 }} />
                </PieChart>
              </ResponsiveContainer>
              <div className="flex-1 space-y-2">
                {distData.map((d) => (
                  <div key={d.name} className="flex items-center gap-2">
                    <div className="w-2.5 h-2.5 rounded-full" style={{ background: CLASS_COLORS[d.name] || '#64748b' }} />
                    <span className="text-xs text-slate-400 capitalize">{d.name}</span>
                    <span className="ml-auto text-xs font-mono text-slate-300">{String(d.value)}</span>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <div className="h-32 flex items-center justify-center text-slate-500 text-sm">
              No analyses yet. <Link to="/dashboard/analyze" className="text-electric-400 ml-1 hover:underline">Start one →</Link>
            </div>
          )}
        </div>
      </div>

      {/* Recent activity */}
      <div className="glass-card p-6">
        <div className="flex items-center justify-between mb-6">
          <div className="flex items-center gap-2">
            <Clock size={18} className="text-electric-400" />
            <h3 className="font-semibold text-slate-100">Recent Analyses</h3>
          </div>
          <Link to="/dashboard/history" className="text-sm text-electric-400 hover:text-electric-300 flex items-center gap-1">
            View all <ArrowRight size={14} />
          </Link>
        </div>
        {stats?.recent_predictions && stats.recent_predictions.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-white/5">
                  <th className="text-left pb-3 text-slate-500 font-medium">File</th>
                  <th className="text-left pb-3 text-slate-500 font-medium">Image task</th>
                  <th className="text-left pb-3 text-slate-500 font-medium">Research result</th>
                  <th className="text-left pb-3 text-slate-500 font-medium">Model confidence</th>
                  <th className="text-left pb-3 text-slate-500 font-medium">Date</th>
                </tr>
              </thead>
              <tbody>
                {stats.recent_predictions.slice(0, 5).map((p: { id: string; original_filename: string; model_name: string; predicted_label: string; confidence: number; created_at: string }) => (
                  <tr key={p.id} className="table-row">
                    <td className="py-3 text-slate-300 truncate max-w-[140px]">{p.original_filename}</td>
                    <td className="py-3"><span className="badge badge-blue">{getClassifierLabel(p.model_name)}</span></td>
                    <td className="py-3 text-slate-200 capitalize">{p.predicted_label}</td>
                    <td className="py-3">
                      <span className={`font-mono text-xs ${p.confidence > 0.8 ? 'text-emerald-400' : p.confidence > 0.6 ? 'text-amber-400' : 'text-red-400'}`}>
                        {(p.confidence * 100).toFixed(1)}%
                      </span>
                    </td>
                    <td className="py-3 text-slate-500 text-xs">{new Date(p.created_at).toLocaleDateString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="text-center py-8 text-slate-500">
            <Brain size={32} className="mx-auto mb-2 opacity-30" />
            <p className="text-sm">No analyses yet.</p>
            <Link to="/dashboard/analyze" className="text-electric-400 text-sm hover:underline mt-1 inline-block">Analyze your first image →</Link>
          </div>
        )}
      </div>
    </div>
  )
}
