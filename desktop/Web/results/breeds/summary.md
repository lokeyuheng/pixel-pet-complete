# Species and breed results (Oxford-IIIT Pet)

- photos: 400 (200 cats, 200 dogs)
- species accuracy (cat vs dog): 0.943
- breed accuracy, breeds that exist in ImageNet (217 photos): top-1 0.889, top-5 0.995
- photos whose breed is not in ImageNet: 183 (the model can't name these)
- dogs that got a breed colour recipe: 0.361
- classification time: 30 ms per photo (mean)

| True \ Predicted | cat | dog | unsure |
| --- | --- | --- | --- |
| cat | 179 | 10 | 11 |
| dog | 0 | 198 | 2 |

| Breed | Photos | Top-1 accuracy |
| --- | --- | --- |
| Persian | 15 | 1.00 |
| Siamese | 15 | 1.00 |
| saint_bernard | 9 | 1.00 |
| basset_hound | 8 | 1.00 |
| pug | 8 | 1.00 |
| german_shorthaired | 8 | 1.00 |
| keeshond | 8 | 1.00 |
| pomeranian | 8 | 1.00 |
| american_pit_bull_terrier | 5 | 1.00 |
| japanese_chin | 8 | 1.00 |
| english_setter | 6 | 1.00 |
| english_cocker_spaniel | 7 | 1.00 |
| Egyptian_Mau | 14 | 0.93 |
| wheaten_terrier | 9 | 0.89 |
| chihuahua | 8 | 0.88 |
| newfoundland | 6 | 0.83 |
| leonberger | 11 | 0.82 |
| samoyed | 11 | 0.82 |
| miniature_pinscher | 10 | 0.80 |
| scottish_terrier | 9 | 0.78 |
| great_pyrenees | 4 | 0.75 |
| boxer | 7 | 0.71 |
| yorkshire_terrier | 7 | 0.71 |
| beagle | 7 | 0.57 |
| staffordshire_bull_terrier | 9 | 0.56 |