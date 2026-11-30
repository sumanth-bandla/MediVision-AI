// src/pages/DatasetPage.tsx
import { useQuery } from '@tanstack/react-query'
import { motion } from 'framer-motion'
import { Database, AlertTriangle, Info } from 'lucide-react'
import { getDatasetInfo } from '../services/api'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts'

const CLASS_COLORS: Record<string, string> = {
  glioma: '#0ea5e9', meningioma: '#a855f7', notumor: '#10b981', pituitary: '#f59e0b',
  nv: '#06b6d4', mel: '#8b5cf6', bkl: '#f97316', bcc: '#ef4444', akiec: '#84cc16', df: '#ec4899', vasc: '#14b8a6',
  NORMAL: '#10b981', PNEUMONIA: '#f59e0b',
}

export default function DatasetPage() {
  const { data: info } = useQuery({ queryKey: ['dataset-info'], queryFn: () => getDatasetInfo().then(r => r.data) })

  return (
    <div className="p-6 lg:p-8 space-y-8">
      <div>
        <h1 className="text-3xl font-bold text-slate-100 flex items-center gap-3">
          <Database className="text-electric-400" size={28} /> Dataset Information
        </h1>
        <p className="text-slate-400 mt-1">Detailed metadata about the training datasets and class distributions</p>
      </div>

      {/* Brain Tumor MRI */}
      <div className="glass-card p-6">
        <div className="flex items-start justify-between mb-6">
          <div>
            <h2 className="text-xl font-bold text-slate-100">🧠 Brain Tumor MRI Dataset</h2>
            <p className="text-slate-400 text-sm mt-1">Primary training dataset — Balanced 4-class MRI classification</p>
          </div>
          <span className="badge badge-green">Balanced</span>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
          {[
            { label: 'Total Images', value: info?.brain_tumor?.total_images || '5,600+' },
            { label: 'Training', value: info?.brain_tumor?.train_images || '5,600' },
            { label: 'Testing', value: info?.brain_tumor?.test_images || '1,600' },
            { label: 'Classes', value: info?.brain_tumor?.num_classes || '4' },
          ].map(({ label, value }) => (
            <div key={label} className="glass-card p-4 text-center">
              <p className="text-2xl font-bold text-electric-300">{String(value)}</p>
              <p className="text-xs text-slate-500 mt-1">{label}</p>
            </div>
          ))}
        </div>

        <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
          {[
            { name: 'glioma', label: 'Glioma', train: 1400, test: 400, desc: 'Malignant brain tumor' },
            { name: 'meningioma', label: 'Meningioma', train: 1400, test: 400, desc: 'Usually benign tumor' },
            { name: 'notumor', label: 'No Tumor', train: 1400, test: 400, desc: 'Healthy brain MRI' },
            { name: 'pituitary', label: 'Pituitary', train: 1400, test: 400, desc: 'Pituitary gland tumor' },
          ].map((c) => (
            <motion.div key={c.name} className="glass-card p-4"
              initial={{ opacity: 0, y: 12 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true }}>
              <div className="flex items-center gap-2 mb-2">
                <div className="w-2.5 h-2.5 rounded-full" style={{ background: CLASS_COLORS[c.name] }} />
                <span className="font-medium text-slate-200 text-sm">{c.label}</span>
              </div>
              <p className="text-xs text-slate-500 mb-3">{c.desc}</p>
              <div className="text-xs space-y-1">
                <div className="flex justify-between">
                  <span className="text-slate-500">Train</span>
                  <span className="font-mono text-slate-300">{c.train}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Test</span>
                  <span className="font-mono text-slate-300">{c.test}</span>
                </div>
              </div>
              <div className="mt-3 h-1.5 bg-white/5 rounded-full overflow-hidden">
                <div className="h-full progress-bar" style={{ width: '100%' }} />
              </div>
            </motion.div>
          ))}
        </div>
      </div>

      {/* Chest X-ray */}
      <div className="glass-card p-6">
        <div className="flex items-start justify-between mb-6">
          <div>
            <h2 className="text-xl font-bold text-slate-100">Chest X-ray Dataset</h2>
            <p className="text-slate-400 text-sm mt-1">Separate 2-class research task: NORMAL or PNEUMONIA</p>
          </div>
          <span className="badge badge-yellow">Imbalanced</span>
        </div>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-5">
          {[
            { label: 'Total Images', value: info?.chest_xray?.total_images ?? '5,856' },
            { label: 'Training Source', value: info?.chest_xray?.train_images ?? '5,216' },
            { label: 'Validation', value: info?.chest_xray?.validation_images ?? '16' },
            { label: 'Testing', value: info?.chest_xray?.test_images ?? '624' },
          ].map(({ label, value }) => (
            <div key={label} className="glass-card p-4 text-center">
              <p className="text-2xl font-bold text-electric-300">{String(value)}</p>
              <p className="text-xs text-slate-500 mt-1">{label}</p>
            </div>
          ))}
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {[
            { name: 'NORMAL', label: 'Normal', train: 1341, test: 234 },
            { name: 'PNEUMONIA', label: 'Pneumonia', train: 3875, test: 390 },
          ].map((item) => (
            <div key={item.name} className="glass-card p-4">
              <div className="flex items-center gap-2 mb-3">
                <span className="w-2.5 h-2.5 rounded-full" style={{ background: CLASS_COLORS[item.name] }} />
                <span className="font-medium text-slate-200 text-sm">{item.label}</span>
              </div>
              <div className="flex justify-between text-xs">
                <span className="text-slate-500">Training</span><span className="font-mono text-slate-300">{item.train}</span>
              </div>
              <div className="mt-1 flex justify-between text-xs">
                <span className="text-slate-500">Test</span><span className="font-mono text-slate-300">{item.test}</span>
              </div>
            </div>
          ))}
        </div>
        <p className="mt-4 text-xs text-slate-500">This classifier is for chest X-rays only; it is not a general X-ray model.</p>
      </div>

      {/* HAM10000 */}
      <div className="glass-card p-6">
        <div className="flex items-start justify-between mb-6">
          <div>
            <h2 className="text-xl font-bold text-slate-100">🔬 HAM10000 Skin Lesion Dataset</h2>
            <p className="text-slate-400 text-sm mt-1">Reference dataset only; this image type is not available for predictions.</p>
          </div>
          <span className="badge badge-yellow">Reference only</span>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
          <div className="glass-card p-4 text-center"><p className="text-2xl font-bold text-electric-300">10,015</p><p className="text-xs text-slate-500 mt-1">Total Images</p></div>
          <div className="glass-card p-4 text-center"><p className="text-2xl font-bold text-electric-300">7</p><p className="text-xs text-slate-500 mt-1">Classes</p></div>
          <div className="glass-card p-4 text-center"><p className="text-2xl font-bold text-electric-300">600×450</p><p className="text-xs text-slate-500 mt-1">Image Size</p></div>
          <div className="glass-card p-4 text-center"><p className="text-2xl font-bold text-amber-400">67%</p><p className="text-xs text-slate-500 mt-1">NV (dominant class)</p></div>
        </div>

        <div className="glass-card p-5 border-amber-500/20 bg-amber-500/5 mb-5 flex items-start gap-3">
          <AlertTriangle size={16} className="text-amber-400 mt-0.5 flex-shrink-0" />
          <div>
            <p className="text-sm font-medium text-amber-300 mb-1">Class Imbalance Research Dataset</p>
            <p className="text-xs text-amber-200/70">
              The HAM10000 dataset exhibits severe class imbalance. The 'nv' (melanocytic nevi) class contains 6,705 images (67%)
              while 'df' (dermatofibroma) contains only 115 (1.1%). This dataset is used to research weighted sampling, focal loss,
              and augmentation techniques for handling imbalanced medical datasets.
            </p>
          </div>
        </div>

        <div className="h-56">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={[
              { name: 'nv', count: 6705 }, { name: 'mel', count: 1113 }, { name: 'bkl', count: 1099 },
              { name: 'bcc', count: 514 }, { name: 'akiec', count: 327 }, { name: 'vasc', count: 142 }, { name: 'df', count: 115 }
            ]} margin={{ left: 10, right: 10 }}>
              <XAxis dataKey="name" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip contentStyle={{ background: '#0a1a38', border: '1px solid rgba(255,255,255,0.1)', borderRadius: 8 }} />
              <Bar dataKey="count" radius={[4, 4, 0, 0]}>
                {['nv', 'mel', 'bkl', 'bcc', 'akiec', 'vasc', 'df'].map(k => (
                  <Cell key={k} fill={CLASS_COLORS[k] || '#64748b'} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Ethics */}
      <div className="glass-card p-6">
        <div className="flex items-center gap-2 mb-4">
          <Info size={18} className="text-electric-400" />
          <h3 className="font-semibold text-slate-100">Dataset Ethics & Limitations</h3>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm text-slate-400">
          {[
            ['Geographic Bias', 'HAM10000 was collected predominantly from European populations. Models may generalize poorly across diverse skin tones.'],
            ['Acquisition Bias', 'Dataset images were captured under controlled dermoscopy conditions. Models may fail on consumer smartphone photos.'],
            ['Label Quality', 'Diagnoses were verified by consensus among dermatologists, but histopathological confirmation is not universal.'],
            ['Not Clinical Grade', 'Models trained on these datasets are research tools and have not undergone clinical validation for diagnostic use.'],
          ].map(([title, body]) => (
            <div key={title} className="glass-card p-4">
              <p className="font-medium text-slate-200 mb-1">{title}</p>
              <p className="text-xs">{body}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
