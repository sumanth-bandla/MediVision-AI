// src/pages/HistoryPage.tsx
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { motion } from 'framer-motion'
import { History, Search, Trash2, FileText, ChevronRight, Filter } from 'lucide-react'
import { getHistory, getObservationHistory, deleteHistoryItem, generateReport } from '../services/api'
import toast from 'react-hot-toast'
import type { AnalysisResult } from '../types'
import { getClassifierLabel } from '../utils/medicalLabels'

export default function HistoryPage() {
  const qc = useQueryClient()
  const [search, setSearch] = useState('')
  const [modelFilter, setModelFilter] = useState('all')
  const [dateFilter, setDateFilter] = useState('')
  const [page, setPage] = useState(1)

  const {
    data,
    isLoading,
    error: historyError,
    refetch: refetchHistory,
  } = useQuery({
    queryKey: ['history', page, modelFilter],
    queryFn: () => getHistory({ page, limit: 10, model: modelFilter !== 'all' ? modelFilter : undefined }).then(r => r.data)
  })
  const {
    data: observationData,
    isError: observationHistoryError,
    error: observationError,
    refetch: refetchObservationHistory,
  } = useQuery({
    queryKey: ['observation-history'],
    queryFn: () => getObservationHistory({ page: 1, limit: 10 }).then(r => r.data),
  })

  const deleteMut = useMutation({
    mutationFn: (id: string) => deleteHistoryItem(id),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['history'] }); toast.success('Analysis deleted') },
    onError: () => toast.error('Failed to delete'),
  })

  const downloadPDF = async (id: string, filename: string) => {
    try {
      const { data: blob } = await generateReport(id)
      const url = URL.createObjectURL(new Blob([blob]))
      const a = document.createElement('a')
      a.href = url; a.download = `medivision-report-${filename}.pdf`; a.click()
      URL.revokeObjectURL(url)
      toast.success('Report downloaded')
    } catch {
      toast.error('Could not generate report')
    }
  }

  const analyses: AnalysisResult[] = data?.items || []
  const filtered = analyses.filter(a =>
    (a.original_filename.toLowerCase().includes(search.toLowerCase()) ||
    a.predicted_label.toLowerCase().includes(search.toLowerCase())) &&
    (!dateFilter || new Date(a.created_at).toISOString().slice(0, 10) === dateFilter)
  )

  return (
    <div className="p-6 lg:p-8 space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-slate-100 flex items-center gap-3">
          <History className="text-electric-400" size={28} /> Analysis History
        </h1>
        <p className="text-slate-400 mt-1">Your saved analyses — private to your account</p>
      </div>

      {/* Filters */}
      <div className="flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search size={16} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-500" />
          <input
            value={search} onChange={(e) => setSearch(e.target.value)}
            className="input-field pl-10" placeholder="Search by filename or prediction…"
          />
        </div>
        <div className="relative">
          <Filter size={16} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-500" />
          <select
            value={modelFilter} onChange={(e) => setModelFilter(e.target.value)}
            className="input-field pl-10 pr-8 appearance-none"
          >
            <option value="all">All image classifiers</option>
            <option value="ResNet50">Brain MRI classifier A</option>
            <option value="VGG16">Brain MRI classifier B</option>
            <option value="CustomCNN">Brain MRI classifier C</option>
            <option value="ChestXRayResNet50">Chest X-ray classifier</option>
          </select>
        </div>
        <input
          type="date"
          value={dateFilter}
          onChange={(e) => setDateFilter(e.target.value)}
          className="input-field sm:w-44"
          aria-label="Filter by date"
        />
      </div>

      {/* Table */}
      <div className="glass-card overflow-hidden">
        {historyError && data && (
          <div role="alert" className="flex items-center justify-between gap-3 border-b border-amber-400/20 bg-amber-400/5 p-4 text-sm text-amber-200">
            <span>{historyError instanceof Error ? historyError.message : 'Could not refresh analysis history.'}</span>
            <button type="button" onClick={() => void refetchHistory()} className="btn-secondary text-xs py-1 px-3">
              Retry
            </button>
          </div>
        )}
        {isLoading ? (
          <div className="p-12 text-center text-slate-500">Loading…</div>
        ) : !data && historyError ? (
          <div role="alert" className="p-8 text-center">
            <p className="text-sm text-amber-200">
              {historyError instanceof Error ? historyError.message : 'Could not load analysis history.'}
            </p>
            <button type="button" onClick={() => void refetchHistory()} className="btn-secondary mt-4 text-sm">
              Retry loading history
            </button>
          </div>
        ) : filtered.length === 0 ? (
          <div className="p-12 text-center">
            <History size={40} className="mx-auto text-slate-700 mb-3" />
            <p className="text-slate-400">No analyses found</p>
            <Link to="/dashboard/analyze" className="text-electric-400 text-sm hover:underline mt-1 inline-block">
              Analyze your first image →
            </Link>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="border-b border-white/5">
                <tr>
                  {['File', 'Image task', 'Research result', 'Model confidence', 'Date', 'Actions'].map(h => (
                    <th key={h} className="text-left px-5 py-4 text-slate-500 font-medium">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {filtered.map((a, i) => (
                  <motion.tr key={a.id} className="table-row"
                    initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.04 }}>
                    <td className="px-5 py-4 text-slate-300 max-w-[160px] truncate">{a.original_filename}</td>
                    <td className="px-5 py-4"><span className="badge badge-blue">{getClassifierLabel(a.model_name)}</span></td>
                    <td className="px-5 py-4 text-slate-200 capitalize">{a.predicted_label}</td>
                    <td className="px-5 py-4">
                      <span className={`font-mono text-xs font-semibold ${a.confidence > 0.8 ? 'text-emerald-400' : a.confidence > 0.6 ? 'text-amber-400' : 'text-red-400'}`}>
                        {(a.confidence * 100).toFixed(1)}%
                      </span>
                    </td>
                    <td className="px-5 py-4 text-slate-500 text-xs">{new Date(a.created_at).toLocaleDateString()}</td>
                    <td className="px-5 py-4">
                      <div className="flex items-center gap-2">
                        <Link to={`/dashboard/history/${a.id}`}
                          className="p-1.5 hover:bg-white/10 rounded-lg text-slate-400 hover:text-slate-200 transition-colors">
                          <ChevronRight size={15} />
                        </Link>
                        <button onClick={() => downloadPDF(a.id, a.original_filename)}
                          className="p-1.5 hover:bg-electric-400/10 rounded-lg text-slate-400 hover:text-electric-400 transition-colors">
                          <FileText size={15} />
                        </button>
                        <button onClick={() => { if (confirm('Delete this analysis?')) deleteMut.mutate(a.id) }}
                          className="p-1.5 hover:bg-red-500/10 rounded-lg text-slate-400 hover:text-red-400 transition-colors">
                          <Trash2 size={15} />
                        </button>
                      </div>
                    </td>
                  </motion.tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <section className="space-y-3">
        <div>
          <h2 className="text-xl font-semibold text-slate-200">AI visual observations</h2>
          <p className="text-sm text-slate-500">Separate provider-generated notes; not classifier predictions.</p>
        </div>
        {observationHistoryError ? (
          <div role="alert" className="glass-card flex items-center justify-between gap-3 p-4 text-sm text-amber-200">
            <span>{observationError instanceof Error ? observationError.message : 'Observation history could not be loaded.'}</span>
            <button type="button" onClick={() => void refetchObservationHistory()} className="btn-secondary text-xs py-1 px-3">
              Retry
            </button>
          </div>
        ) : observationData?.items?.length ? (
          <div className="space-y-3">
            {observationData.items.map((item: {
              id: string
              scan_type: string
              original_filename: string
              model_name: string
              result: { summary: string; image_quality: string }
              created_at: string
              disclaimer: string
            }) => (
              <article key={item.id} className="glass-card p-5 space-y-2">
                <div className="flex flex-wrap justify-between gap-2 text-sm">
                  <span className="text-slate-200">{item.original_filename}</span>
                  <span className="badge badge-blue">{item.scan_type === 'chest_xray' ? 'Chest X-ray' : 'Brain MRI'}</span>
                </div>
                <p className="text-sm text-slate-300">{item.result.summary}</p>
                <p className="text-xs text-slate-500">
                  Image quality: {item.result.image_quality} · {item.model_name} · {new Date(item.created_at).toLocaleString()}
                </p>
                <p className="text-xs text-amber-200/70">{item.disclaimer}</p>
              </article>
            ))}
          </div>
        ) : (
          <div className="glass-card p-5 text-sm text-slate-500">No saved visual observations yet.</div>
        )}
      </section>

      {/* Pagination */}
      {data && data.total > 10 && (
        <div className="flex items-center justify-between">
          <p className="text-sm text-slate-500">
            Showing {((page - 1) * 10) + 1}–{Math.min(page * 10, data.total)} of {data.total}
          </p>
          <div className="flex gap-2">
            <button onClick={() => setPage(p => Math.max(1, p - 1))} disabled={page === 1}
              className="btn-secondary text-sm py-2 px-4 disabled:opacity-40">Previous</button>
            <button onClick={() => setPage(p => p + 1)} disabled={page * 10 >= data.total}
              className="btn-secondary text-sm py-2 px-4 disabled:opacity-40">Next</button>
          </div>
        </div>
      )}
    </div>
  )
}
