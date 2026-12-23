# Gesture classifier results

## subject wise

| Method | Accuracy | Macro-P | Macro-R | Macro-F1 |
| --- | --- | --- | --- | --- |
| rf | 0.734 | 0.693 | 0.734 | 0.709 |
| rules | 0.801 | 0.825 | 0.801 | 0.788 |
| mediapipe | 0.628 | 0.644 | 0.628 | 0.594 |

## random frames

| Method | Accuracy | Macro-P | Macro-R | Macro-F1 |
| --- | --- | --- | --- | --- |
| rf | 0.994 | 0.995 | 0.994 | 0.994 |
| rules | 0.817 | 0.853 | 0.817 | 0.806 |
| mediapipe | 0.635 | 0.649 | 0.635 | 0.601 |

## Final model

- parameters: {'n_estimators': 50, 'max_depth': None}
- prediction time: 1.15 ms per frame
- most important features: ratio_index (0.076), pinch_dist (0.064), y11 (0.054), ratio_middle (0.051), y12 (0.051)
