# Interaction results

2 session(s): P01_session1_log.csv, P02_session1_log.csv

- frames per second (whole pipeline, all classifiers logging): 28.5
- MediaPipe hand tracking time: 4.2 ms per frame (median)

| Classifier | Filter | Success | Wrong | Missed | Duplicates | Latency (s, median) | Filter delay (s, median) | False triggers / min |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| rf | no filter | 0.56 | 0.44 | 0.00 | 0.65 | 1.26 | 0.00 | 83.0 |
| rf | light | 0.71 | 0.29 | 0.00 | 0.27 | 1.42 | 0.07 | 21.5 |
| rf | default | 0.77 | 0.21 | 0.02 | 0.17 | 1.52 | 0.20 | 6.0 |
| rf | strict | 0.79 | 0.06 | 0.15 | 0.04 | 1.64 | 0.33 | 0.0 |
| rules | no filter | 0.42 | 0.56 | 0.02 | 0.96 | 1.22 | 0.00 | 84.0 |
| rules | light | 0.65 | 0.35 | 0.00 | 0.58 | 1.33 | 0.07 | 55.5 |
| rules | default | 0.69 | 0.31 | 0.00 | 0.23 | 1.43 | 0.13 | 35.0 |
| rules | strict | 0.69 | 0.29 | 0.02 | 0.10 | 1.56 | 0.29 | 20.0 |
| mediapipe | no filter | 0.60 | 0.19 | 0.21 | 0.42 | 1.34 | 0.00 | 15.0 |
| mediapipe | light | 0.60 | 0.10 | 0.29 | 0.29 | 1.41 | 0.06 | 5.5 |
| mediapipe | default | 0.65 | 0.04 | 0.31 | 0.15 | 1.63 | 0.20 | 1.0 |
| mediapipe | strict | 0.33 | 0.04 | 0.62 | 0.04 | 2.05 | 0.67 | 0.0 |

Success rate per gesture (default filter):

| Gesture | rf | rules | mediapipe |
| --- | --- | --- | --- |
| open_palm | 0.83 | 1.00 | 1.00 |
| point | 0.83 | 0.83 | 1.00 |
| fist | 0.33 | 0.33 | 0.50 |
| thumbs_up | 0.83 | 0.50 | 0.67 |
| peace | 0.83 | 0.67 | 1.00 |
| pinch | 0.83 | 0.50 | 0.00 |
| middle_finger | 0.67 | 0.67 | 0.00 |
| wave | 1.00 | 1.00 | 1.00 |

Latency includes the person's reaction time to the on-screen cue; filter delay is the part added by the stability filter.