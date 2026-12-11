export type AnalysisModelName = 'ResNet50' | 'ChestXRayResNet50'

export function getAnalysisEndpoint(modelName: string): string {
  switch (modelName) {
    case 'ResNet50':
      return '/api/analyze/brain-mri'
    case 'ChestXRayResNet50':
      return '/api/analyze/chest-xray'
    default:
      throw new Error(`Unsupported analysis model: ${modelName}`)
  }
}
