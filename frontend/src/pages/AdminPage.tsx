// src/pages/AdminPage.tsx
import { useQuery } from '@tanstack/react-query'
import { Shield, Activity, Server } from 'lucide-react'
import { getHealth, getModels } from '../services/api'
import { getClassifierLabel } from '../utils/medicalLabels'

export default function AdminPage() {
  const { data: health } = useQuery({ queryKey: ['health'], queryFn: () => getHealth().then(r => r.data) })
  const { data: models } = useQuery({ queryKey: ['models'], queryFn: () => getModels().then(r => r.data) })

  return (
    <div className="p-6 lg:p-8 space-y-8">
      <div>
        <h1 className="text-3xl font-bold text-slate-100 flex items-center gap-3">
          <Shield className="text-amber-400" size={28} /> Admin Panel
        </h1>
        <p className="text-slate-400 mt-1">System management — restricted to administrators</p>
      </div>

      {/* System health */}
      <div className="glass-card p-6">
        <div className="flex items-center gap-2 mb-5">
          <Server size={16} className="text-electric-400" />
          <h3 className="font-semibold text-slate-100">System Health</h3>
          <div className={`ml-auto w-2 h-2 rounded-full ${health?.status === 'ok' ? 'bg-emerald-400 animate-pulse' : 'bg-red-400'}`} />
        </div>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {[
            { label: 'API Status', value: health?.status || '—' },
            { label: 'PyTorch', value: health?.torch_version || '—' },
            { label: 'CUDA', value: health?.cuda_available ? `Available (${health.cuda_device})` : 'CPU Only' },
            { label: 'Models Loaded', value: health?.models_loaded || '0' },
          ].map(({ label, value }) => (
            <div key={label} className="glass-card p-4">
              <p className="text-xs text-slate-500 mb-1">{label}</p>
              <p className="text-sm font-semibold text-slate-200 font-mono">{String(value)}</p>
            </div>
          ))}
        </div>
      </div>

      {/* Model status */}
      <div className="glass-card p-6">
        <div className="flex items-center gap-2 mb-5">
          <Activity size={16} className="text-electric-400" />
          <h3 className="font-semibold text-slate-100">Research Classifier Status</h3>
        </div>
        {models?.length > 0 ? (
          <div className="space-y-3">
            {models.map((m: { id: string; name: string; status: string; accuracy: number; dataset: string; created_at: string }) => (
              <div key={m.id} className="flex items-center justify-between p-4 glass-card">
                <div>
                  <p className="font-medium text-slate-200">{getClassifierLabel(m.name)}</p>
                  <p className="text-xs text-slate-500">Dataset: {m.dataset} · Created: {new Date(m.created_at).toLocaleDateString()}</p>
                </div>
                <div className="flex items-center gap-4">
                  <span className="font-mono text-sm text-electric-300">{(m.accuracy * 100).toFixed(1)}% acc</span>
                  <span className={`badge ${m.status === 'ready' ? 'badge-green' : m.status === 'training' ? 'badge-yellow' : 'badge-red'}`}>
                    {m.status === 'ready' ? 'Evaluated' : m.status === 'training' ? 'Training' : 'Not yet trained'}
                  </span>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-slate-500 text-sm">No models registered yet.</p>
        )}
      </div>
    </div>
  )
}
