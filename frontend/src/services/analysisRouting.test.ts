import { describe, expect, it } from 'vitest'
import { getAnalysisEndpoint } from './analysisRouting'

describe('analysis model routing', () => {
  it('routes each supported model to its matching scan endpoint', () => {
    expect(getAnalysisEndpoint('ResNet50')).toBe('/api/analyze/brain-mri')
    expect(getAnalysisEndpoint('ChestXRayResNet50')).toBe('/api/analyze/chest-xray')
  })

  it('rejects unknown model names instead of defaulting to Brain MRI', () => {
    expect(() => getAnalysisEndpoint('Chest X-ray')).toThrow('Unsupported analysis model')
  })
})
