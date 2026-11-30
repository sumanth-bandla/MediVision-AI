// src/pages/ModelLabPage.tsx
import { useQuery } from '@tanstack/react-query'
import { motion } from 'framer-motion'
import { FlaskConical, TrendingUp, Clock, HardDrive, Award } from 'lucide-react'
import { getModelComparison, getModelTrainingHistory } from '../services/api'
import { useState } from 'react'
import {
  LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, Legend,
  RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar,
  BarChart, Bar, CartesianGrid
} from 'recharts'
import type { ModelComparison, TrainingHistory } from '../types'

const MODEL_COLORS: Record<string, string> = {
  ResNet50: '#0ea5e9', VGG16: '#a855f7', CustomCNN: '#10b981', ChestXRayResNet50: '#f59e0b'
}

const METRICS = [
  { key: 'accuracy', label: 'Accuracy' },
  { key: 'precision', label: 'Precision' },
  { key: 'recall', label: 'Recall' },
  { key: 'f1_score', label: 'F1-Score' },
]

export default function ModelLabPage() {
  const [activeModel, setActiveModel] = useState('ResNet50')
  const [activeTab, setActiveTab] = useState<'overview' | 'training' | 'radar'>('overview')

  const { data: comparison, isLoading } = useQuery({
    queryKey: ['model-comparison'],
    queryFn: () => getModelComparison().then(r => r.data)
  })

  const { data: history } = useQuery({
    queryKey: ['model-history', activeModel],
    queryFn: () => getModelTrainingHistory(activeModel).then(r => r.data),
  })

  const models: ModelComparison[] = comparison || []

  const radarData = METRICS.map(({ key, label }) => {
    const entry: Record<string, string | number> = { metric: label }
    models.forEach(m => {
      const value = m[key as keyof ModelComparison]
      entry[m.display_name] = m.status === 'ready' && typeof value === 'number'
        ? parseFloat((value * 100).toFixed(1))
        : 0
    })
    return entry
  })

  const barData = models.map(m => ({
    name: m.display_name,
    Accuracy: parseFloat((m.accuracy * 100).toFixed(1)),
    'F1-Score': parseFloat((m.f1_score * 100).toFixed(1)),
    Precision: parseFloat((m.precision * 100).toFixed(1)),
    Recall: parseFloat((m.recall * 100).toFixed(1)),
    color: MODEL_COLORS[m.model_name]
  }))

  const trainingData: TrainingHistory[] = history?.history || []

  const tabs = [
    { id: 'overview', label: 'Performance Overview' },
    { id: 'training', label: 'Training Curves' },
    { id: 'radar', label: 'Radar Comparison' },
  ] as const

  return (
    <div className="p-6 lg:p-8 space-y-8">
      <div>
        <h1 className="text-3xl font-bold text-slate-100 flex items-center gap-3">
          <FlaskConical className="text-electric-400" size={28} /> Model Comparison Lab
        </h1>
        <p className="text-slate-400 mt-1">Compare task-specific models for brain MRI and chest X-ray research</p>
      </div>

      {isLoading ? (
        <div className="text-center py-16 text-slate-500">Loading model metrics…</div>
      ) : models.length === 0 ? (
        <div className="glass-card p-12 text-center">
          <FlaskConical size={48} className="mx-auto text-slate-700 mb-4" />
          <h3 className="text-lg font-semibold text-slate-300 mb-2">No model metrics available</h3>
          <p className="text-sm text-slate-500">Train the models using the ML pipeline first, then run evaluation.</p>
          <code className="block mt-4 text-xs text-electric-300 bg-navy-800 p-3 rounded-lg text-left">
            cd ml && python training/train_all.py
          </code>
        </div>
      ) : (
        <>
          {/* Model cards */}
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-5">
            {models.map((m, i) => (
              <motion.div
                key={m.model_name}
                className={`glass-card p-5 cursor-pointer transition-all duration-200
                  ${activeModel === m.model_name ? 'border-electric-400/40 shadow-glow' : 'hover:border-white/20'}`}
                onClick={() => setActiveModel(m.model_name)}
                initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.1 }}
              >
                <div className="flex items-center justify-between mb-4">
                  <div>
                    <p className="font-bold text-slate-100">{m.display_name}</p>
                    <p className="text-xs text-slate-500 mt-0.5">{m.model_name}</p>
                  </div>
                  <span className={`badge ${m.status === 'ready' ? 'badge-green' : 'badge-yellow'}`}>
                    {m.status === 'ready' ? 'Available' : m.status === 'training' ? 'Training' : 'Not available'}
                  </span>
                </div>
                <div className="space-y-2">
                  {METRICS.map(({ key, label }) => (
                    <div key={key} className="flex justify-between text-sm">
                      <span className="text-slate-500">{label}</span>
                      <span className="font-mono text-slate-200">
                        {m.status === 'ready' && typeof m[key as keyof ModelComparison] === 'number'
                          ? `${(((m[key as keyof ModelComparison] as number) * 100).toFixed(1))}%`
                          : 'Not available'}
                      </span>
                    </div>
                  ))}
                  {m.model_size_mb && (
                    <div className="flex justify-between text-sm pt-2 border-t border-white/5">
                      <span className="text-slate-500 flex items-center gap-1"><HardDrive size={12} /> Size</span>
                      <span className="font-mono text-slate-400">{m.model_size_mb.toFixed(0)} MB</span>
                    </div>
                  )}
                  {m.inference_time_ms && (
                    <div className="flex justify-between text-sm">
                      <span className="text-slate-500 flex items-center gap-1"><Clock size={12} /> Inference</span>
                      <span className="font-mono text-slate-400">{m.inference_time_ms.toFixed(0)} ms</span>
                    </div>
                  )}
                </div>
              </motion.div>
            ))}
          </div>

          {/* Tabs */}
          <div className="flex gap-2 border-b border-white/5">
            {tabs.map(t => (
              <button key={t.id} onClick={() => setActiveTab(t.id)}
                className={`px-4 py-2.5 text-sm font-medium transition-all duration-200 border-b-2 -mb-px
                  ${activeTab === t.id ? 'text-electric-300 border-electric-400' : 'text-slate-500 border-transparent hover:text-slate-300'}`}>
                {t.label}
              </button>
            ))}
          </div>

          {/* Tab content */}
          {activeTab === 'overview' && (
            <motion.div className="glass-card p-6" initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
              <h3 className="font-semibold text-slate-100 mb-6 flex items-center gap-2">
                <Award size={16} className="text-electric-400" /> Metric Comparison
              </h3>
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={barData} margin={{ left: 10, right: 20, bottom: 10 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                  <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                  <YAxis domain={[0, 100]} tickFormatter={(v) => `${v}%`} tick={{ fontSize: 11 }} />
                  <Tooltip formatter={(v) => [`${v}%`]} contentStyle={{ background: '#0a1a38', border: '1px solid rgba(255,255,255,0.1)', borderRadius: 8 }} />
                  <Legend />
                  <Bar dataKey="Accuracy" fill="#0ea5e9" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="F1-Score" fill="#a855f7" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="Precision" fill="#10b981" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="Recall" fill="#f59e0b" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </motion.div>
          )}

          {activeTab === 'training' && (
            <motion.div className="space-y-6" initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
              {/* Model selector */}
              <div className="flex gap-2">
                {models.map(m => (
                  <button key={m.model_name} onClick={() => setActiveModel(m.model_name)}
                    className={`px-4 py-2 text-sm font-medium rounded-lg transition-all duration-200
                      ${activeModel === m.model_name ? 'text-white' : 'text-slate-400 hover:text-slate-200'}`}
                    style={activeModel === m.model_name ? { background: MODEL_COLORS[m.model_name] + '40', border: `1px solid ${MODEL_COLORS[m.model_name]}` } : {}}>
                    {m.display_name}
                  </button>
                ))}
              </div>

              {trainingData.length > 0 ? (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  <div className="glass-card p-6">
                    <h4 className="text-sm font-medium text-slate-300 mb-4 flex items-center gap-2">
                      <TrendingUp size={14} className="text-electric-400" /> Accuracy Curves
                    </h4>
                    <ResponsiveContainer width="100%" height={220}>
                      <LineChart data={trainingData}>
                        <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                        <XAxis dataKey="epoch" tick={{ fontSize: 11 }} label={{ value: 'Epoch', position: 'insideBottom', offset: -5, fill: '#64748b', fontSize: 11 }} />
                        <YAxis domain={[0, 1]} tickFormatter={(v) => `${(v * 100).toFixed(0)}%`} tick={{ fontSize: 11 }} />
                        <Tooltip formatter={(v: number) => `${(v * 100).toFixed(1)}%`} contentStyle={{ background: '#0a1a38', border: '1px solid rgba(255,255,255,0.1)', borderRadius: 8 }} />
                        <Legend />
                        <Line type="monotone" dataKey="train_accuracy" stroke="#0ea5e9" name="Train Acc" dot={false} strokeWidth={2} />
                        <Line type="monotone" dataKey="val_accuracy" stroke="#06b6d4" name="Val Acc" dot={false} strokeWidth={2} strokeDasharray="5 5" />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                  <div className="glass-card p-6">
                    <h4 className="text-sm font-medium text-slate-300 mb-4">Loss Curves</h4>
                    <ResponsiveContainer width="100%" height={220}>
                      <LineChart data={trainingData}>
                        <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                        <XAxis dataKey="epoch" tick={{ fontSize: 11 }} />
                        <YAxis tick={{ fontSize: 11 }} />
                        <Tooltip contentStyle={{ background: '#0a1a38', border: '1px solid rgba(255,255,255,0.1)', borderRadius: 8 }} />
                        <Legend />
                        <Line type="monotone" dataKey="train_loss" stroke="#ef4444" name="Train Loss" dot={false} strokeWidth={2} />
                        <Line type="monotone" dataKey="val_loss" stroke="#f97316" name="Val Loss" dot={false} strokeWidth={2} strokeDasharray="5 5" />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              ) : (
                <div className="glass-card p-8 text-center text-slate-500">
                  No training history available for {activeModel}. Train the model first.
                </div>
              )}
            </motion.div>
          )}

          {activeTab === 'radar' && (
            <motion.div className="glass-card p-6" initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
              <h3 className="font-semibold text-slate-100 mb-6">Multi-Metric Radar</h3>
              <ResponsiveContainer width="100%" height={340}>
                <RadarChart data={radarData}>
                  <PolarGrid stroke="rgba(255,255,255,0.08)" />
                  <PolarAngleAxis dataKey="metric" tick={{ fill: '#94a3b8', fontSize: 12 }} />
                  <PolarRadiusAxis angle={90} domain={[0, 100]} tick={{ fill: '#475569', fontSize: 10 }} />
                  {models.map(m => (
                    <Radar key={m.model_name} name={m.display_name} dataKey={m.display_name}
                      stroke={MODEL_COLORS[m.model_name]} fill={MODEL_COLORS[m.model_name]}
                      fillOpacity={0.15} strokeWidth={2} />
                  ))}
                  <Legend />
                  <Tooltip contentStyle={{ background: '#0a1a38', border: '1px solid rgba(255,255,255,0.1)', borderRadius: 8 }} />
                </RadarChart>
              </ResponsiveContainer>
            </motion.div>
          )}
        </>
      )}
    </div>
  )
}
