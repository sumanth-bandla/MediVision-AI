import { HelpCircle, Upload, Eye, FileText, ShieldCheck, Mail } from 'lucide-react'

const ITEMS = [
  { icon: Upload, title: 'How do I analyze an image?', text: 'Open New Image Analysis, choose a supported medical image type, upload one image, select an available model, and run analysis.' },
  { icon: Eye, title: 'What is Grad-CAM?', text: 'Grad-CAM is a visual explanation that shows regions that influenced a model. It is not proof of disease location.' },
  { icon: FileText, title: 'How do reports work?', text: 'Open My Reports or My Analysis History and download a PDF for a saved analysis.' },
  { icon: ShieldCheck, title: 'Is my analysis private?', text: 'Saved analyses are restricted to the logged-in account through authentication and database permissions.' },
]

export default function HelpPage() {
  return (
    <div className="p-6 lg:p-8 max-w-4xl space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-slate-100 flex items-center gap-3">
          <HelpCircle className="text-electric-400" size={28} /> Help & Support
        </h1>
        <p className="text-slate-400 mt-1">Simple guidance for using MediVision AI</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {ITEMS.map(({ icon: Icon, title, text }) => (
          <div key={title} className="glass-card p-5">
            <Icon size={20} className="text-electric-400 mb-3" />
            <h2 className="font-semibold text-slate-100">{title}</h2>
            <p className="mt-2 text-sm leading-relaxed text-slate-400">{text}</p>
          </div>
        ))}
      </div>

      <div className="glass-card p-5 border-amber-500/20 bg-amber-500/5">
        <h2 className="font-semibold text-amber-300">Research use only</h2>
        <p className="mt-2 text-sm text-amber-200/70">
          MediVision AI is not a clinically validated diagnostic tool. Do not use its predictions for medical decisions.
          Consult a qualified healthcare professional.
        </p>
      </div>

      <a href="mailto:support@medivision.ai" className="btn-secondary inline-flex items-center gap-2">
        <Mail size={16} /> Contact Support
      </a>
    </div>
  )
}
