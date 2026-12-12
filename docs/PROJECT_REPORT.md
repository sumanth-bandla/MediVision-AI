# MediVision AI: Medical Image Classification Project

## Aim and scope

This research and education project classifies brain MRI images into glioma, meningioma, no tumor, and pituitary tumor, and chest X-rays into normal or pneumonia. It demonstrates a training pipeline, model evaluation, an API, and visual explanations. It is not a clinical product and must not be used to diagnose or guide treatment.

## Data and split

The local brain MRI dataset has 4,832 images in `Training/` and 537 images in the held-out `Testing/` directory. The training folder contains 1,176 glioma, 1,127 meningioma, 1,197 no-tumor, and 1,332 pituitary images. The project reserves 15% of `Training/` (724 images) for validation and trains on the remaining 4,108 images. The `Testing/` directory is used only for final evaluation.

These counts show modest imbalance in this MRI split: the largest class is about 1.18 times the smallest. The separate HAM10000 imbalance experiment is intended for a more severely imbalanced seven-class skin-lesion dataset; its results must only be reported after that dataset is supplied and the experiment is actually run. Dataset images are local and are not redistributed in this repository.

## Models

| Model | Initialization | Fine-tuning approach |
| --- | --- | --- |
| ResNet-50 | ImageNet pretrained weights | Fine-tune the later residual blocks and a new four-class head |
| VGG16 | ImageNet pretrained weights | Freeze the feature extractor and train a new four-class head |
| CustomCNN | Random initialization | Train the convolutional feature extractor and classification head from scratch |

The comparison uses the same MRI classes, train/validation/test split, image size, augmentation pipeline, optimizer, and metric definitions. Seeded runs improve repeatability. A single run does not measure variation across random seeds.

## Training and evaluation

Training uses AdamW with a learning rate of 0.0001, weight decay of 0.0001, cosine learning-rate decay, gradient clipping, and early stopping (patience 12, maximum 50 epochs by default). The comparison run records its seed, epoch count, training time, and held-out metrics. The 537-image test split is not used for model selection.

Reported measures are accuracy, macro precision, macro recall, and macro F1, with per-class results, a confusion matrix, and one-vs-rest ROC curves. Macro metrics give each class equal weight and help expose failures hidden by aggregate accuracy. Results are in `docs/model_comparison_results.json` and the confusion-matrix/ROC plots are in `docs/model_comparison_figures/` once the comparison run finishes.

## Data augmentation and class imbalance

Augmentation is applied only to training images. The MRI pipeline resizes to 256×256, randomly crops to 224×224, flips horizontally (probability 0.5) and vertically (0.2), rotates by up to 15°, varies brightness/contrast/saturation/hue slightly, applies small translations and scale changes, and randomly erases a small region (probability 0.1). Images are normalized using ImageNet channel statistics. Validation and test images receive only deterministic resizing and normalization; this prevents evaluation leakage.

Augmentation increases the variety of examples seen by the model; it does not create new independent patients or fix biased labels. Transformations must preserve the medically relevant finding. For X-rays in particular, aggressive color changes or flips should be avoided unless clinically justified. The configured class-weighted loss, weighted random sampler, and focal loss provide additional options when training data are genuinely imbalanced. These techniques should be compared using macro F1/recall and per-class error analysis on an untouched test set. Because this MRI split is close to balanced, the default comparison does not apply class reweighting. The HAM10000 five-strategy experiment is separate and is not claimed as completed without its data and output artifacts.

## Results

The comparison table and plots are generated from the held-out test set after training. Do not substitute validation scores for test scores or claim a model is superior from accuracy alone. Include the recorded epoch count and the limitations of this small, single-dataset evaluation when discussing the results.

## Ethical considerations and safe use

- **Patient safety and intended use:** This is a classroom research prototype, not a clinically validated diagnostic device. Outputs can be wrong and must not replace radiologist review or clinical judgment.
- **Bias and representativeness:** The local dataset does not establish performance across hospitals, scanners, acquisition protocols, ages, sexes, ethnic groups, or comorbidities. A high score on this split cannot establish fairness or generalization. Subgroup evaluation and external-site validation would be required before any clinical study.
- **Privacy and consent:** Medical images are sensitive health data. Use only data with appropriate permissions, remove identifiers, restrict access, encrypt transfers/storage, set retention limits, and avoid sending patient data to third-party services without an approved legal and privacy review.
- **Uncertainty and explanation:** Softmax confidence is not a calibrated probability of disease. Grad-CAM heatmaps are exploratory visualizations, not proof that the model used valid anatomy or reasoning. The interface includes a research-use disclaimer and should communicate known limitations beside outputs.
- **Human oversight and accountability:** Any future clinical research must define who reviews predictions, how disagreements and failures are escalated, how users are trained, and who is accountable for decisions. The system should fail safely when input type, image quality, model, or environment is unsupported.
- **Monitoring and change control:** A real deployment would require prospective validation, monitoring for data drift and unequal error rates, incident reporting, versioned datasets/models, and a documented rollback process. Updates should be revalidated before use.

These considerations align with the [WHO guidance on ethics and governance of AI for health](https://www.who.int/publications/i/item/9789240029200) and the [FDA/Health Canada/MHRA transparency principles for machine-learning medical devices](https://www.fda.gov/medical-devices/super-intelligence-enabled-medical-devices/transparency-machine-learning-enabled-medical-devices-guiding-principles).

## Limitations and next steps

The current dataset is small and locally stored, the comparison is a single run, and no external clinical validation has been performed. Report the actual held-out metrics and trained epoch counts; do not describe this prototype as ready for care. The independent HAM10000 imbalance experiment requires its dataset and should be reported separately from the MRI/X-ray classifiers.
