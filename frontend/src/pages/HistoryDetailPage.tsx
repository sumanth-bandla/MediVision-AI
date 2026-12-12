// src/pages/HistoryDetailPage.tsx
import { useEffect, useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { motion } from 'framer-motion'
import { ArrowLeft, Trash2, FileText, AlertTriangle, Info } from 'lucide-react'
import { getApiAssetUrl, getHistoryItem, deleteHistoryItem, generateReport } from '../services/api'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts'
import { useNavigate } from 'react-router-dom'
import toast from 'react-hot-toast'
import { getClassifierLabel } from '../utils/medicalLabels'

const CLASS_COLORS: Record<string, string> = {
  glioma: '#0ea5e9', meningioma: '#a855f7', notumor: '#10b981', pituitary: '#f59e0b',
  nv: '#06b6d4', mel: '#8b5cf6', bkl: '#f97316', bcc: '#ef4444', akiec: '#84cc16', df: '#ec4899', vasc: '#14b8a6'
}

export default function HistoryDetailPage() {
  const { id } = useParams<{ id: string }>()
  const [gradcamError, setGradcamError] = useState(false)
  const navigate = useNavigate()
  const qc = useQueryClient()

  const {
    data,
    isLoading,
    isError,
    error,
    refetch,
  } = useQuery({
    queryKey: ['history-item', id],
    queryFn: () => getHistoryItem(id!).then(r => r.data),
    enabled: !!id
  })

  const deleteMut = useMutation({
    mutationFn: () => deleteHistoryItem(id!),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['history'] }); toast.success('Deleted'); navigate('/dashboard/history') },
    onError: () => toast.error('Failed to delete'),
  })

  useEffect(() => {
    setGradcamError(false)
  }, [id])

  const downloadPDF = async () => {
    try {
      const { data: blob } = await generateReport(id!)
      const url = URL.createObjectURL(new Blob([blob]))
      const a = document.createElement('a')
      a.href = url; a.download = `medivision-report-${id}.pdf`; a.click()
      URL.revokeObjectURL(url)
      toast.success('Report downloaded')
    } catch { toast.error('Could not generate report') }
  }

  if (isLoading) return <div className="p-8 text-slate-500">Loading…</div>
  if (!data && isError) {
    return (
      <div role="alert" className="p-8 text-center">
        <p className="text-sm text-amber-200">
          {error instanceof Error ? error.message : 'Could not load this analysis.'}
        </p>
        <button type="button" onClick={() => void refetch()} className="btn-secondary mt-4 text-sm">
          Retry loading analysis
        </button>
      </div>
    )
  }
  if (!data) return <div className="p-8 text-red-400">Analysis not found.</div>

  const probData = Object.entries(data.probabilities).map(([k, v]) => ({
    name: k, value: parseFloat(((v as number) * 100).toFixed(2)), fill: CLASS_COLORS[k] || '#64748b'
  })).sort((a, b) => b.value - a.value)

  return (
    <div className="p-6 lg:p-8 space-y-6">
      {isError && (
        <div role="alert" className="flex items-center justify-between gap-3 rounded-xl border border-amber-400/20 bg-amber-400/5 p-4 text-sm text-amber-200">
          <span>{error instanceof Error ? error.message : 'Could not refresh this analysis.'}</span>
          <button type="button" onClick={() => void refetch()} className="btn-secondary text-xs py-1 px-3">
            Retry
          </button>
        </div>
      )}
      <div className="flex items-center justify-between">
        <Link to="/dashboard/history" className="flex items-center gap-2 text-slate-400 hover:text-slate-200 transition-colors text-sm">
          <ArrowLeft size={16} /> Back to History
        </Link>
        <div className="flex gap-2">
          <button onClick={downloadPDF} className="btn-secondary text-sm py-2 px-4 flex items-center gap-2">
            <FileText size={14} /> Download PDF
          </button>
          <button onClick={() => { if (confirm('Delete?')) deleteMut.mutate() }} className="btn-danger flex items-center gap-2">
            <Trash2 size={14} /> Delete
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Info */}
        <motion.div className="glass-card p-6 space-y-4" initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }}>
          <h2 className="text-xl font-bold text-slate-100">Analysis Details</h2>
          {[
            ['File', data.original_filename],
            ['Research classifier', getClassifierLabel(data.model_name)],
            ['Image dataset', data.dataset],
            ['Research result', data.predicted_label],
            ['Model confidence', `${(data.confidence * 100).toFixed(2)}%`],
            ['Processing time', `${data.inference_time_ms.toFixed(1)} ms`],
            ['Analyzed At', new Date(data.created_at).toLocaleString()],
          ].map(([k, v]) => (
            <div key={k} className="flex justify-between py-2 border-b border-white/5 last:border-0">
              <span className="text-slate-500 text-sm">{k}</span>
              <span className={`text-sm font-medium ${k === 'Prediction' ? 'text-electric-300 capitalize' : 'text-slate-200'}`}>{v}</span>
            </div>
          ))}
        </motion.div>

        {/* Probabilities */}
        <motion.div className="glass-card p-6" initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 }}>
          <h3 className="font-semibold text-slate-100 mb-4">Class Probabilities</h3>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={probData} layout="vertical" margin={{ left: 10, right: 20 }}>
              <XAxis type="number" domain={[0, 100]} tickFormatter={(v) => `${v}%`} tick={{ fontSize: 11 }} />
              <YAxis type="category" dataKey="name" tick={{ fontSize: 11 }} width={85} />
              <Tooltip formatter={(v) => [`${v}%`, 'Probability']}
                contentStyle={{ background: '#0a1a38', border: '1px solid rgba(255,255,255,0.1)', borderRadius: 8 }} />
              <Bar dataKey="value" radius={4}>
                {probData.map((e, i) => <Cell key={i} fill={e.fill} />)}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </motion.div>

        {/* Grad-CAM */}
        <motion.div className="glass-card p-6" initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.2 }}>
          <h3 className="font-semibold text-slate-100 mb-3 flex items-center gap-2">
            <Info size={16} className="text-electric-400" /> Grad-CAM Visualization
          </h3>
          {data.gradcam_url && !gradcamError ? (
            <>
              <img
                src={getApiAssetUrl(data.gradcam_url)}
                alt="Grad-CAM heatmap"
                onError={() => setGradcamError(true)}
                className="w-full rounded-xl"
              />
              <p className="text-xs text-slate-500 mt-2">The highlighted areas show regions the model focused on.</p>
            </>
          ) : (
            <p role="status" className="text-sm text-slate-500">
              {data.gradcam_message || 'Grad-CAM image is unavailable for this analysis.'}
            </p>
          )}
        </motion.div>

        {/* Disclaimer */}
        <motion.div className="glass-card p-5 border-amber-500/20 bg-amber-500/5"
          initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.3 }}>
          <div className="flex items-start gap-3">
            <AlertTriangle size={16} className="text-amber-400 mt-0.5" />
            <p className="text-xs text-amber-200/70">{data.disclaimer}</p>
          </div>
        </motion.div>
      </div>
    </div>
  )
}
