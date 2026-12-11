import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Eye, Info, Image as ImageIcon, ChevronDown } from 'lucide-react'
import { getApiAssetUrl, getHistory } from '../services/api'
import type { AnalysisResult } from '../types'
import { getClassifierLabel } from '../utils/medicalLabels'

export default function AIExplanationPage() {
  const [selectedId, setSelectedId] = useState('')
  const [gradcamError, setGradcamError] = useState(false)
  const { data, isLoading } = useQuery({
    queryKey: ['history', 'explanation'],
    queryFn: () => getHistory({ page: 1, limit: 50 }).then(r => r.data),
  })

  const analyses: AnalysisResult[] = (data?.items || []).filter(
    (item: AnalysisResult) => item.gradcam_url
  )
  const selected = analyses.find((item) => item.id === selectedId) || analyses[0]

  return (
    <div className="p-6 lg:p-8 space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-slate-100 flex items-center gap-3">
          <Eye className="text-electric-400" size={28} /> AI Explanation
        </h1>
        <p className="text-slate-400 mt-1">Review real Grad-CAM output from your saved analyses</p>
      </div>

      <div className="glass-card p-4 border-amber-500/20 bg-amber-500/5 flex items-start gap-3">
        <Info size={16} className="text-amber-400 mt-0.5 flex-shrink-0" />
        <p className="text-xs text-amber-200/80">
          Grad-CAM highlights areas that influenced the model. It is an explanation aid, not proof of a disease location
          or a clinical diagnosis.
        </p>
      </div>

      {isLoading ? (
        <div className="glass-card p-12 text-center text-slate-500">Loading explanations…</div>
      ) : analyses.length === 0 ? (
        <div className="glass-card p-12 text-center">
          <ImageIcon size={42} className="mx-auto text-slate-700 mb-3" />
          <p className="font-medium text-slate-300">No Grad-CAM explanation is available yet</p>
          <p className="mt-1 text-sm text-slate-500">Run and save an analysis using a model that provides Grad-CAM.</p>
        </div>
      ) : (
        <>
          <div className="glass-card p-4">
            <label className="text-sm font-medium text-slate-300 block mb-2">Choose an analysis</label>
            <div className="relative">
              <select
                value={selected?.id || ''}
                onChange={(event) => {
                  setSelectedId(event.target.value)
                  setGradcamError(false)
                }}
                className="input-field appearance-none pr-10"
              >
                {analyses.map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.original_filename} — {item.predicted_label} ({getClassifierLabel(item.model_name)})
                  </option>
                ))}
              </select>
              <ChevronDown size={16} className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-500" />
            </div>
          </div>

          {selected && (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <div className="glass-card p-5">
                <h2 className="font-semibold text-slate-100 mb-3">Original image</h2>
                {selected.processed_image_url ? (
                  <img src={selected.processed_image_url} alt="Original medical image" className="w-full rounded-xl" />
                ) : (
                  <div className="h-64 rounded-xl bg-white/[0.03] flex items-center justify-center text-sm text-slate-500">
                    Original image preview unavailable
                  </div>
                )}
              </div>
              <div className="glass-card p-5">
                <h2 className="font-semibold text-slate-100 mb-3">Grad-CAM heatmap</h2>
                {selected.gradcam_url && !gradcamError ? (
                  <img
                    src={getApiAssetUrl(selected.gradcam_url)}
                    alt="Grad-CAM heatmap"
                    onError={() => setGradcamError(true)}
                    className="w-full rounded-xl"
                  />
                ) : (
                  <p role="status" className="text-sm text-slate-500">
                    {selected.gradcam_message || 'Grad-CAM image is unavailable for this analysis.'}
                  </p>
                )}
              </div>
              <div className="glass-card p-5 lg:col-span-2">
                <h2 className="font-semibold text-slate-100 mb-2">What this means</h2>
                <p className="text-sm text-slate-400 leading-relaxed">
                  The selected research classifier, <strong className="text-slate-200">{getClassifierLabel(selected.model_name)}</strong>, returned the result{' '}
                  <strong className="text-slate-200 capitalize">{selected.predicted_label}</strong>. Brighter or warmer
                  areas in the heatmap indicate regions that had more influence in this specific prediction. They do not
                  confirm that an abnormality is present in those areas.
                </p>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  )
}
