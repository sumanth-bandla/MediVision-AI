const CLASSIFIER_LABELS: Record<string, string> = {
  ResNet50: 'Brain MRI classifier A',
  VGG16: 'Brain MRI classifier B',
  CustomCNN: 'Brain MRI classifier C',
  ChestXRayResNet50: 'Chest X-ray classifier',
}

export function getClassifierLabel(identifier?: string | null): string {
  if (!identifier) return 'Research classifier'
  return CLASSIFIER_LABELS[identifier] || identifier
}
