import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { FileText, Search, Download, Calendar } from 'lucide-react'
import { generateReport, getHistory } from '../services/api'
import toast from 'react-hot-toast'
import type { AnalysisResult } from '../types'
import { getClassifierLabel } from '../utils/medicalLabels'

export default function ReportsPage() {
  const [search, setSearch] = useState('')
  const [date, setDate] = useState('')
  const { data, isLoading } = useQuery({
    queryKey: ['history', 'reports'],
    queryFn: () => getHistory({ page: 1, limit: 50 }).then(r => r.data),
  })

  const download = async (item: AnalysisResult) => {
    try {
      const response = await generateReport(item.id)
      const url = URL.createObjectURL(new Blob([response.data]))
      const link = document.createElement('a')
      link.href = url
      link.download = `medivision-report-${item.id.slice(0, 8)}.pdf`
      link.click()
      URL.revokeObjectURL(url)
      toast.success('Report downloaded')
    } catch {
      toast.error('Could not generate the report')
    }
  }

  const reports: AnalysisResult[] = (data?.items || []).filter((item: AnalysisResult) => {
    const matchesText =
      item.original_filename.toLowerCase().includes(search.toLowerCase()) ||
      item.predicted_label.toLowerCase().includes(search.toLowerCase())
    const matchesDate = !date || new Date(item.created_at).toISOString().slice(0, 10) === date
    return matchesText && matchesDate
  })

  return (
    <div className="p-6 lg:p-8 space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-slate-100 flex items-center gap-3">
          <FileText className="text-electric-400" size={28} /> My Reports
        </h1>
        <p className="text-slate-400 mt-1">Generate PDF reports for your saved analyses</p>
      </div>

      <div className="flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search size={16} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-500" />
          <input value={search} onChange={(e) => setSearch(e.target.value)} className="input-field pl-10" placeholder="Search reports…" />
        </div>
        <div className="relative">
          <Calendar size={16} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-500" />
          <input type="date" value={date} onChange={(e) => setDate(e.target.value)} className="input-field pl-10" />
        </div>
      </div>

      {isLoading ? (
        <div className="glass-card p-12 text-center text-slate-500">Loading reports…</div>
      ) : reports.length === 0 ? (
        <div className="glass-card p-12 text-center">
          <FileText size={42} className="mx-auto text-slate-700 mb-3" />
          <p className="font-medium text-slate-300">No reports available</p>
          <p className="text-sm text-slate-500 mt-1">Save an analysis to make a PDF report available.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {reports.map((item) => (
            <div key={item.id} className="glass-card p-5">
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0">
                  <p className="truncate font-semibold text-slate-200">{item.original_filename}</p>
                  <p className="mt-1 text-xs text-slate-500">{new Date(item.created_at).toLocaleString()}</p>
                </div>
                <span className="badge badge-blue flex-none">{getClassifierLabel(item.model_name)}</span>
              </div>
              <div className="mt-4 border-t border-white/5 pt-4 flex items-center justify-between">
                <span className="text-sm text-slate-400 capitalize">{item.predicted_label}</span>
                <button onClick={() => download(item)} className="btn-secondary py-2 px-3 text-xs flex items-center gap-2">
                  <Download size={14} /> Download
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
