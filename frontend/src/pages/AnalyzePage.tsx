// src/pages/AnalyzePage.tsx
import { useState, useCallback } from 'react'
import { useDropzone } from 'react-dropzone'
import { motion, AnimatePresence } from 'framer-motion'
import { Upload, X, Brain, AlertTriangle, CheckCircle, Info } from 'lucide-react'
import { analyzeImage } from '../services/api'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts'
import toast from 'react-hot-toast'
import type { AnalysisResult } from '../types'
import { getClassifierLabel } from '../utils/medicalLabels'

const CLASS_COLORS: Record<string, string> = {
  glioma: '#0ea5e9', meningioma: '#a855f7', notumor: '#10b981', pituitary: '#f59e0b',
  nv: '#06b6d4', mel: '#8b5cf6', bkl: '#f97316', bcc: '#ef4444', akiec: '#84cc16', df: '#ec4899', vasc: '#14b8a6',
  NORMAL: '#10b981', PNEUMONIA: '#f59e0b',
}

export default function AnalyzePage() {
  const [imageType, setImageType] = useState<'brain_mri' | 'chest_xray'>('brain_mri')
  const [file, setFile] = useState<File | null>(null)
  const [preview, setPreview] = useState<string | null>(null)
  const [previewError, setPreviewError] = useState(false)
  const modelName = imageType === 'brain_mri' ? 'ResNet50' : 'ChestXRayResNet50'
  const [analyzing, setAnalyzing] = useState(false)
  const [result, setResult] = useState<AnalysisResult | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [saved, setSaved] = useState(false)

  const onDrop = useCallback((accepted: File[]) => {
    const f = accepted[0]
    if (!f) return
    if (preview) URL.revokeObjectURL(preview)
    setFile(f)
    setPreview(URL.createObjectURL(f))
    setPreviewError(false)
    setResult(null)
    setError(null)
    setSaved(false)
  }, [preview])

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'image/jpeg': ['.jpg', '.jpeg'],
      'image/png': ['.png'],
      'image/bmp': ['.bmp'],
      'image/tiff': ['.tif', '.tiff'],
      'image/webp': ['.webp'],
      'image/gif': ['.gif'],
    },
    maxSize: 20 * 1024 * 1024, // 20MB
    multiple: false,
    onDropRejected: (rejected) => {
      const err = rejected[0]?.errors[0]
      setError(err?.message || 'File rejected. Use JPEG, PNG, BMP, TIFF, WEBP, or GIF up to 20MB.')
    }
  })

  const clearFile = () => {
    if (preview) URL.revokeObjectURL(preview)
    setFile(null)
    setPreview(null)
    setPreviewError(false)
    setResult(null)
    setError(null)
  }

  const selectImageType = (nextType: 'brain_mri' | 'chest_xray') => {
    if (nextType === imageType) return
    if (preview) URL.revokeObjectURL(preview)
    setImageType(nextType)
    setFile(null)
    setPreview(null)
    setPreviewError(false)
    setResult(null)
    setError(null)
    setSaved(false)
  }

  const runAnalysis = async () => {
    if (!file) return
    setAnalyzing(true)
    setError(null)
    setResult(null)
    setSaved(false)

    const form = new FormData()
    form.append('file', file)
    form.append('model_name', modelName)
    form.append('save', 'true')

    try {
      const { data } = await analyzeImage(form)
      setResult(data)
      setSaved(true)
      toast.success('Analysis saved to history')
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Analysis failed. Please try again.')
    } finally {
      setAnalyzing(false)
    }
  }

  const probData = result
    ? Object.entries(result.probabilities).map(([k, v]) => ({
        name: k, value: parseFloat((v * 100).toFixed(2)),
        fill: CLASS_COLORS[k] || '#64748b'
      })).sort((a, b) => b.value - a.value)
    : []

  return (
    <div className="p-6 lg:p-8 space-y-8">
      <div>
        <h1 className="text-3xl font-bold text-slate-100">Analyze Image</h1>
        <p className="text-slate-400 mt-1">Choose the matching image type so the app uses its dedicated classifier.</p>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-8">
        {/* Upload + Config */}
        <div className="space-y-5">
          <div className="glass-card p-5">
            <p className="text-sm font-medium text-slate-300 mb-3">Image type</p>
            <div className="grid grid-cols-2 gap-3">
              <button
                type="button"
                aria-pressed={imageType === 'brain_mri'}
                onClick={() => selectImageType('brain_mri')}
                disabled={analyzing}
                className={`btn-secondary ${imageType === 'brain_mri' ? 'border-cyan-400 text-cyan-200' : ''}`}
              >
                Brain MRI
              </button>
              <button
                type="button"
                aria-pressed={imageType === 'chest_xray'}
                onClick={() => selectImageType('chest_xray')}
                disabled={analyzing}
                className={`btn-secondary ${imageType === 'chest_xray' ? 'border-cyan-400 text-cyan-200' : ''}`}
              >
                Chest X-ray
              </button>
            </div>
            <p className="mt-3 text-xs text-slate-500">
              Brain MRI: glioma, meningioma, no tumor, or pituitary. Chest X-ray: normal or pneumonia.
            </p>
            <p className="mt-2 text-xs text-amber-200/70">
              Upload only the scan type selected above. Other photos or scan types are outside this research model’s supported data and may produce meaningless results.
            </p>
          </div>

          {/* Drop zone */}
          <div
            {...getRootProps()}
            className={`glass-card border-2 border-dashed p-8 text-center cursor-pointer transition-all duration-200
              ${isDragActive ? 'border-electric-400 bg-electric-400/10' : 'border-white/10 hover:border-electric-400/50 hover:bg-white/5'}
              ${file ? 'border-emerald-400/50' : ''}`}
          >
            <input {...getInputProps()} />
            {file && preview ? (
              <div className="relative">
                {previewError ? (
                  <div className="mx-auto flex h-32 max-w-xs flex-col items-center justify-center rounded-xl bg-white/[0.03] text-sm text-slate-400">
                    <Info size={20} className="mb-2 text-slate-500" />
                    Preview unavailable for this format. The image can still be uploaded.
                  </div>
                ) : (
                  <img src={preview} alt="Selected medical image preview" onError={() => setPreviewError(true)} className="max-h-56 mx-auto rounded-xl object-contain" />
                )}
                <button
                  onClick={(e) => { e.stopPropagation(); clearFile() }}
                  className="absolute top-2 right-2 w-7 h-7 bg-red-500/80 hover:bg-red-500 rounded-full flex items-center justify-center transition-colors"
                >
                  <X size={14} className="text-white" />
                </button>
                <div className="mt-3 text-sm text-emerald-400 flex items-center justify-center gap-1">
                  <CheckCircle size={14} /> {file.name} ({(file.size / 1024).toFixed(0)} KB)
                </div>
              </div>
            ) : (
              <div>
                <Upload size={40} className={`mx-auto mb-3 ${isDragActive ? 'text-electric-400' : 'text-slate-500'}`} />
                <p className="text-slate-300 font-medium mb-1">
                  {isDragActive ? 'Drop it here!' : `Drag & drop your ${imageType === 'brain_mri' ? 'brain MRI' : 'chest X-ray'}`}
                </p>
                <p className="text-sm text-slate-500">or click to browse · JPG, PNG, BMP, TIFF, WEBP, GIF · max 20MB</p>
                <div className="mt-4 flex flex-wrap justify-center gap-2">
                  <span className="badge badge-blue text-xs">{imageType === 'brain_mri' ? 'Brain tumor MRI' : 'Chest X-ray'}</span>
                </div>
              </div>
            )}
          </div>

          {error && (
            <div className="flex items-center gap-2 p-3 bg-red-500/10 border border-red-500/30 rounded-xl text-sm text-red-300">
              <AlertTriangle size={16} className="flex-shrink-0" /> {error}
            </div>
          )}

          <button
            onClick={runAnalysis}
            disabled={!file || analyzing}
            className="btn-primary w-full disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
          >
            {analyzing ? (
              <>
                <span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full spinner" />
                Analyzing image…
              </>
            ) : (
              <><Brain size={18} /> Analyze image</>
            )}
          </button>
        </div>

        {/* Results */}
        <AnimatePresence mode="wait">
          {analyzing && (
            <motion.div key="loading" className="glass-card p-8 flex flex-col items-center justify-center gap-4"
              initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
              <div className="relative w-20 h-20">
                <div className="absolute inset-0 rounded-full border-2 border-electric-400/20" />
                <div className="absolute inset-0 rounded-full border-t-2 border-electric-400 spinner" />
                <div className="absolute inset-3 rounded-full border-b-2 border-cyan-400 spinner" style={{ animationDirection: 'reverse' }} />
                <Brain size={20} className="absolute inset-0 m-auto text-electric-400" />
              </div>
              <div className="text-center">
              <p className="text-slate-200 font-medium">Analyzing {imageType === 'brain_mri' ? 'brain MRI' : 'chest X-ray'}</p>
                <p className="text-sm text-slate-500 mt-1">Running deep learning inference…</p>
              </div>
            </motion.div>
          )}

          {result && !analyzing && (
            <motion.div key="result" className="space-y-5"
              initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }}>
              {/* Prediction card */}
              <div className="glass-card p-6 border-emerald-400/20 bg-emerald-400/5">
                <div className="flex items-start justify-between mb-4">
                  <div>
                    <p className="text-sm text-slate-400 mb-1">Predicted Class</p>
                    <p className="text-2xl font-bold text-slate-100 capitalize">{result.predicted_label}</p>
                    <p className="text-sm text-slate-500 mt-0.5">{getClassifierLabel(result.model_name)} · processed in {result.inference_time_ms.toFixed(0)} ms</p>
                  </div>
                  <div className="text-right">
                    <p className="text-sm text-slate-400 mb-1">Confidence</p>
                    <p className={`text-2xl font-bold font-mono ${result.confidence > 0.8 ? 'text-emerald-400' : result.confidence > 0.6 ? 'text-amber-400' : 'text-red-400'}`}>
                      {(result.confidence * 100).toFixed(1)}%
                    </p>
                  </div>
                </div>

                {/* Prob chart */}
                <div className="mt-4">
                  <p className="text-xs text-slate-500 mb-3 font-medium uppercase tracking-wide">Class Probabilities</p>
                  <ResponsiveContainer width="100%" height={160}>
                    <BarChart data={probData} layout="vertical" margin={{ left: 10, right: 20 }}>
                      <XAxis type="number" domain={[0, 100]} tickFormatter={(v) => `${v}%`} tick={{ fontSize: 11 }} />
                      <YAxis type="category" dataKey="name" tick={{ fontSize: 11 }} width={80} />
                      <Tooltip formatter={(v) => [`${v}%`, 'Probability']}
                        contentStyle={{ background: '#0a1a38', border: '1px solid rgba(255,255,255,0.1)', borderRadius: 8 }} />
                      <Bar dataKey="value" radius={4}>
                        {probData.map((entry, i) => <Cell key={i} fill={entry.fill} />)}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              {/* Grad-CAM */}
              {result.gradcam_url && (
                <div className="glass-card p-5">
                  <p className="text-sm font-medium text-slate-300 mb-3 flex items-center gap-2">
                    <Info size={14} className="text-electric-400" /> Grad-CAM Heatmap
                  </p>
                  <img src={result.gradcam_url} alt="Grad-CAM" className="w-full rounded-xl" />
                  <p className="text-xs text-slate-500 mt-2">
                    Highlighted regions indicate where the model focused to make this prediction.
                  </p>
                </div>
              )}

              {/* Disclaimer */}
              <div className="p-4 bg-amber-500/5 border border-amber-500/20 rounded-xl">
                <p className="text-xs text-amber-200/70">{result.disclaimer}</p>
              </div>

              {saved && <p className="text-sm text-emerald-300">Saved to your analysis history.</p>}
            </motion.div>
          )}

          {!analyzing && !result && (
            <motion.div key="empty" className="glass-card p-8 flex flex-col items-center justify-center text-center"
              initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
              <Brain size={48} className="text-slate-700 mb-4" />
              <p className="text-slate-400 font-medium">Upload an image for the selected medical task</p>
              <p className="text-sm text-slate-600 mt-1">Results will appear here</p>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  )
}
