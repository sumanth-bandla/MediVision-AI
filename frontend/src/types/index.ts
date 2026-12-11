// src/types/index.ts
export interface User {
  id: string
  email: string
  full_name?: string
  role: 'user' | 'admin'
  avatar_url?: string
  created_at: string
}

export interface Model {
  id: string
  name: 'ResNet50' | 'VGG16' | 'CustomCNN' | 'ChestXRayResNet50'
  display_name: string
  description: string
  status: 'ready' | 'training' | 'unavailable'
  accuracy: number
  precision: number
  recall: number
  f1_score: number
  roc_auc?: number
  training_time_seconds?: number
  inference_time_ms?: number
  model_size_mb?: number
  num_parameters?: number
  dataset: string
  num_classes: number
  classes: string[]
  checkpoint_path?: string
  created_at: string
}

export interface AnalysisResult {
  id: string
  user_id: string
  model_name: string
  scan_type?: 'brain_mri' | 'chest_xray'
  image_id: string
  original_filename: string
  predicted_class: string
  predicted_label: string
  confidence: number
  probabilities: Record<string, number>
  gradcam_url?: string
  gradcam_status?: 'ready' | 'unavailable'
  gradcam_message?: string
  processed_image_url?: string
  inference_time_ms: number
  created_at: string
  dataset: string
  disclaimer: string
  history_saved?: boolean
  history_status?: 'pending' | 'saved' | 'failed' | 'not_requested'
  history_message?: string
}

export interface VisualObservationResult {
  id: string
  user_id: string
  scan_type: 'brain_mri' | 'chest_xray'
  original_filename: string
  provider: string
  model_name: string
  result: {
    summary: string
    image_quality: string
    observations: string[]
    possible_abnormalities: string[]
    limitations: string[]
  }
  created_at: string
  disclaimer: string
  history_saved: boolean
  history_message: string
}

export interface TrainingHistory {
  epoch: number
  train_loss: number
  train_accuracy: number
  val_loss: number
  val_accuracy: number
}

export interface ModelComparison {
  model_name: string
  display_name: string
  dataset: string
  status?: 'ready' | 'training' | 'unavailable'
  accuracy: number
  precision: number
  recall: number
  f1_score: number
  roc_auc?: number
  training_time_seconds?: number
  inference_time_ms?: number
  model_size_mb?: number
  confusion_matrix?: number[][]
  classes?: string[]
  training_history?: TrainingHistory[]
}

export interface UploadState {
  file: File | null
  preview: string | null
  uploading: boolean
  error: string | null
}

export interface DashboardStats {
  total_images_analyzed: number
  total_analyses: number
  total_reports_generated?: number
  models_available: number
  recent_predictions: AnalysisResult[]
  class_distribution: Record<string, number>
  model_usage: Record<string, number>
}

export interface ClassDistribution {
  class_name: string
  label: string
  count: number
  percentage: number
}

export interface DatasetInfo {
  name: string
  description: string
  num_classes: number
  classes: ClassDistributionEntry[]
  total_images: number
  train_images: number
  test_images: number
  image_size: number[]
  source: string
  imbalanced: boolean
}

export interface ClassDistributionEntry {
  name: string
  label: string
  train_count: number
  test_count: number
  total: number
}

export type NotificationType = 'success' | 'error' | 'info' | 'warning'
