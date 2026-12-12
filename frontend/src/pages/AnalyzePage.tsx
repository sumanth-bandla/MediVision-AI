// src/pages/AnalyzePage.tsx
import { useState, useCallback, useEffect } from 'react'
import { useDropzone } from 'react-dropzone'
import { motion, AnimatePresence } from 'framer-motion'
import { useQueryClient } from '@tanstack/react-query'
import { Upload, X, Brain, AlertTriangle, CheckCircle, Info } from 'lucide-react'
import { analyzeImage, analyzeImageObservations, getApiAssetUrl, getModelStatus, saveAnalysisToHistory } from '../services/api'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts'
import toast from 'react-hot-toast'
import type { AnalysisResult, VisualObservationResult } from '../types'
import { getClassifierLabel } from '../utils/medicalLabels'

const CLASS_COLORS: Record<string, string> = {
  glioma: '#0ea5e9', meningioma: '#a855f7', notumor: '#10b981', pituitary: '#f59e0b',
  nv: '#06b6d4', mel: '#8b5cf6', bkl: '#f97316', bcc: '#ef4444', akiec: '#84cc16', df: '#ec4899', vasc: '#14b8a6',
  NORMAL: '#10b981', PNEUMONIA: '#f59e0b',
}

export default function AnalyzePage() {
  const queryClient = useQueryClient()
  const [imageType, setImageType] = useState<'brain_mri' | 'chest_xray'>('brain_mri')
  const [file, setFile] = useState<File | null>(null)
  const [preview, setPreview] = useState<string | null>(null)
  const [previewError, setPreviewError] = useState(false)
  const [gradcamError, setGradcamError] = useState(false)
  const modelName = imageType === 'brain_mri' ? 'ResNet50' : 'ChestXRayResNet50'
  const [analyzing, setAnalyzing] = useState(false)
  const [result, setResult] = useState<AnalysisResult | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [savedAnalysisId, setSavedAnalysisId] = useState<string | null>(null)
  const [savingAnalysisId, setSavingAnalysisId] = useState<string | null>(null)
  const [modelStatus, setModelStatus] = useState<Record<string, { status: string; reason?: string }>>({})
  const [visionAvailable, setVisionAvailable] = useState(false)
  const [visionReason, setVisionReason] = useState<string | null>(null)
  const [visionAnalyzing, setVisionAnalyzing] = useState(false)
  const [visionError, setVisionError] = useState<string | null>(null)
  const [observations, setObservations] = useState<VisualObservationResult | null>(null)

  useEffect(() => {
    const loadStatus = async () => {
      try {
        const { data } = await getModelStatus()
        setVisionAvailable(Boolean(data.vision_observations?.configured))
        setVisionReason(data.vision_observations?.reason || null)
        setModelStatus(Object.fromEntries(
          data.models.map((model: { name: string; status: string; reason?: string }) =>
            [model.name, { status: model.status, reason: model.reason }]
          )
        ))
      } catch (e) {
        setError(e instanceof Error ? e.message : 'Could not check model availability')
      }
    }
    void loadStatus()
  }, [])

  const onDrop = useCallback((accepted: File[]) => {
    const f = accepted[0]
    if (!f) return
    if (preview) URL.revokeObjectURL(preview)
    setFile(f)
    setPreview(URL.createObjectURL(f))
    setPreviewError(false)
    setGradcamError(false)
    setResult(null)
    setError(null)
    setObservations(null)
    setVisionError(null)
    setGradcamError(false)
    setSavedAnalysisId(null)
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
    setGradcamError(false)
    setResult(null)
    setError(null)
    setObservations(null)
    setVisionError(null)
    setSavedAnalysisId(null)
  }

  const selectImageType = (nextType: 'brain_mri' | 'chest_xray') => {
    if (nextType === imageType) return
    if (preview) URL.revokeObjectURL(preview)
    setImageType(nextType)
    setFile(null)
    setPreview(null)
    setPreviewError(false)
    setGradcamError(false)
    setResult(null)
    setError(null)
    setObservations(null)
    setVisionError(null)
    setSavedAnalysisId(null)
  }

  const saveResult = async (analysisId: string) => {
    setSavingAnalysisId(analysisId)
    try {
      const { data } = await saveAnalysisToHistory(analysisId)
      setSavedAnalysisId(analysisId)
      setResult((current) => current?.id === analysisId
        ? { ...current, ...data }
        : current)
      void queryClient.invalidateQueries({ queryKey: ['history'] })
      toast.success('Analysis saved to history')
    } catch (e: unknown) {
      const message = e instanceof Error ? e.message : 'Could not save this result. Please retry.'
      setResult((current) => current?.id === analysisId
        ? { ...current, history_saved: false, history_status: 'failed', history_message: message }
        : current)
    } finally {
      setSavingAnalysisId((current) => current === analysisId ? null : current)
    }
  }

  const runAnalysis = async () => {
    if (!file) return
    setAnalyzing(true)
    setError(null)
    setResult(null)
    setObservations(null)
    setVisionError(null)
    setGradcamError(false)
    setSavedAnalysisId(null)

    const form = new FormData()
    form.append('file', file)
    form.append('model_name', modelName)
    form.append('save', 'true')

    try {
      const { data } = await analyzeImage(form, modelName)
      setResult(data)
      if (data.history_status === 'pending') {
        void saveResult(data.id)
      } else if (data.history_saved) {
        setSavedAnalysisId(data.id)
        void queryClient.invalidateQueries({ queryKey: ['history'] })
      }
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Analysis failed. Please try again.')
    } finally {
      setAnalyzing(false)
    }
  }

  const runVisualObservations = async () => {
    if (!file) return
    setVisionAnalyzing(true)
    setVisionError(null)
    const form = new FormData()
    form.append('file', file)
    form.append('scan_type', imageType)
    try {
      const { data } = await analyzeImageObservations(form)
      setObservations(data)
      if (data.history_saved) {
        void queryClient.invalidateQueries({ queryKey: ['observation-history'] })
        toast.success('Visual observations saved to history')
      } else {
        toast.error(data.history_message)
      }
    } catch (e: unknown) {
      setVisionError(e instanceof Error ? e.message : 'Visual observations failed. Please retry.')
    } finally {
      setVisionAnalyzing(false)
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
              Select the matching scan type. The API rejects clear filename mismatches, but cannot reliably identify modality from arbitrary JPEG/PNG pixels; verify the image before analysis.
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
              {file && (
                <button
                  type="button"
                  onClick={runAnalysis}
                  disabled={analyzing}
                  className="ml-auto rounded-lg border border-red-400/30 px-3 py-1 text-xs text-red-200 hover:bg-red-400/10"
                >
                  Retry
                </button>
              )}
            </div>
          )}

          {modelStatus[modelName] && (
            <div className={`rounded-xl border p-3 text-xs ${
              modelStatus[modelName].status === 'ready'
                ? 'border-emerald-400/30 bg-emerald-400/5 text-emerald-300'
                : 'border-amber-400/30 bg-amber-400/5 text-amber-200'
            }`}>
              {modelStatus[modelName].status === 'ready'
                ? 'Selected model is ready.'
                : modelStatus[modelName].reason || 'Selected model is unavailable.'}
            </div>
          )}

          <button
            onClick={runAnalysis}
            disabled={!file || analyzing || modelStatus[modelName]?.status === 'unavailable'}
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

          <div className="glass-card p-5 space-y-3">
            <div>
              <p className="font-medium text-slate-200">Optional AI visual observations</p>
              <p className="text-xs text-slate-500 mt-1">
                Separate Gemini-generated observations. This can run independently of the trained classifier.
              </p>
            </div>
            {!visionAvailable && (
              <p className="text-xs text-amber-200/80">
                {visionReason || 'Gemini visual observations are not configured on the backend.'}
              </p>
            )}
            {visionError && (
              <div role="alert" className="flex items-center justify-between gap-3 text-sm text-red-300">
                <span>{visionError}</span>
                <button type="button" onClick={runVisualObservations} disabled={visionAnalyzing || !visionAvailable}
                  className="rounded-lg border border-red-400/30 px-3 py-1 text-xs text-red-200">
                  Retry
                </button>
              </div>
            )}
            <button
              type="button"
              onClick={runVisualObservations}
              disabled={!file || !visionAvailable || visionAnalyzing}
              className="btn-secondary disabled:opacity-50"
            >
              {visionAnalyzing ? 'Generating observations…' : observations ? 'Regenerate observations' : 'Generate visual observations'}
            </button>
            {observations && (
              <div className="space-y-3 border-t border-white/10 pt-4 text-sm">
                <p className="text-slate-200">{observations.result.summary}</p>
                <p className="text-xs text-slate-400">Image quality: {observations.result.image_quality}</p>
                {[
                  { title: 'Observations', items: observations.result.observations },
                  { title: 'Possible abnormalities for review', items: observations.result.possible_abnormalities },
                  { title: 'Limitations', items: observations.result.limitations },
                ].map(({ title, items }) => (
                  <div key={title}>
                    <p className="text-xs font-semibold uppercase tracking-wide text-slate-400">{title}</p>
                    <ul className="mt-1 list-disc pl-5 text-slate-300">
                      {items.map((item, index) => <li key={`${title}-${index}`}>{item}</li>)}
                    </ul>
                  </div>
                ))}
                <p className="text-xs text-amber-200/80">{observations.disclaimer}</p>
                {!observations.history_saved && (
                  <p className="text-xs text-amber-200">{observations.history_message}</p>
                )}
                <button
                  type="button"
                  onClick={() => {
                    const report = new Blob([JSON.stringify(observations, null, 2)], { type: 'application/json' })
                    const url = URL.createObjectURL(report)
                    const anchor = document.createElement('a')
                    anchor.href = url
                    anchor.download = `medivision-observations-${observations.id}.json`
                    anchor.click()
                    URL.revokeObjectURL(url)
                  }}
                  className="text-xs text-electric-300 hover:underline"
                >
                  Download observation report
                </button>
              </div>
            )}
          </div>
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
                    <p className="text-sm text-slate-500 mt-0.5">
                      {result.scan_type === 'chest_xray' ? 'Chest X-ray' : 'Brain MRI'} · {getClassifierLabel(result.model_name)} · processed in {result.inference_time_ms.toFixed(0)} ms
                    </p>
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

              {/* Original image and Grad-CAM */}
              <div className="grid grid-cols-1 gap-5">
                <div className="glass-card p-5">
                  <p className="text-sm font-medium text-slate-300 mb-3">Original image</p>
                  {preview && !previewError ? (
                    <img
                      src={preview}
                      alt="Original uploaded medical image"
                      onError={() => setPreviewError(true)}
                      className="max-h-80 w-full rounded-xl object-contain"
                    />
                  ) : (
                    <p className="text-sm text-slate-500">The original image preview is no longer available.</p>
                  )}
                </div>
                <div className="glass-card p-5">
                  <p className="text-sm font-medium text-slate-300 mb-3 flex items-center gap-2">
                    <Info size={14} className="text-electric-400" /> Grad-CAM Heatmap
                  </p>
                  {result.gradcam_url && !gradcamError ? (
                    <>
                      <img
                        src={getApiAssetUrl(result.gradcam_url)}
                        alt="Grad-CAM heatmap"
                        onError={() => setGradcamError(true)}
                        className="max-h-80 w-full rounded-xl object-contain"
                      />
                      <p className="text-xs text-slate-500 mt-2">
                        Highlighted regions indicate where the model focused; they are not proof of an abnormality.
                      </p>
                    </>
                  ) : (
                    <p role="status" className="text-sm text-slate-400">
                      {result.gradcam_message || 'Grad-CAM is unavailable for this analysis.'}
                    </p>
                  )}
                </div>
              </div>

              {/* Disclaimer */}
              <div className="p-4 bg-amber-500/5 border border-amber-500/20 rounded-xl">
                <p className="text-xs text-amber-200/70">{result.disclaimer}</p>
              </div>

              {savedAnalysisId === result.id ? (
                <p role="status" className="text-sm text-emerald-300">Saved to your analysis history.</p>
              ) : (
                <div role="status" className="flex items-center justify-between gap-3 rounded-xl border border-amber-400/20 bg-amber-400/5 p-3 text-sm text-amber-200">
                  <span>
                    {savingAnalysisId === result.id
                      ? 'Saving result to your history…'
                      : result.history_message || 'Result is not saved to history yet.'}
                  </span>
                  {savingAnalysisId !== result.id && (
                    <button
                      type="button"
                      onClick={() => void saveResult(result.id)}
                      className="shrink-0 rounded-lg border border-amber-300/30 px-3 py-1 text-xs hover:bg-amber-300/10"
                    >
                      Retry save
                    </button>
                  )}
                </div>
              )}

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
