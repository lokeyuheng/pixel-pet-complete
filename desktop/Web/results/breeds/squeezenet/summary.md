# SqueezeNet 1.1 species and breed results (Oxford-IIIT Pet)

Desktop evaluation using the same photographs as the web ViT benchmark. See [individual predictions](per_image.csv).

- Photos evaluated — 400 (200 cats and 200 dogs)
- Species accuracy — 340/400 (85.0%)
- Breed top-1 accuracy — 159/217 (73.3%)
- Breed top-5 accuracy — 204/217 (94.0%)
- Photos without a mapped breed label — 183
- Dog predictions with a matching coat palette — 99/236 (41.9%)
- Mean classification time — 34.3 ms per photo, including model loading and preprocessing, excluding segmentation and sprite generation.

## Species predictions

| Actual species | Predicted cat | Predicted dog | Unsure |
|---|---:|---:|---:|
| Cat | 141 | 37 | 22 |
| Dog | 0 | 199 | 1 |

Uncertain predictions count as incorrect. Breed scoring uses the project’s Oxford-to-ImageNet mapping, which includes approximate matches. Labels are ranked within the predicted species. All five cat labels fit in the top five.

## Top-1 accuracy by mapped breed

| Breed | Photos | Correct | Top-1 accuracy |
|---|---:|---:|---:|
| Keeshond | 8 | 8 | 100.0% |
| Pug | 8 | 8 | 100.0% |
| Siamese | 15 | 15 | 100.0% |
| Persian | 15 | 14 | 93.3% |
| Samoyed | 11 | 10 | 90.9% |
| Wheaten terrier | 9 | 8 | 88.9% |
| German shorthaired | 8 | 7 | 87.5% |
| Pomeranian | 8 | 7 | 87.5% |
| Beagle | 7 | 6 | 85.7% |
| Egyptian mau | 14 | 12 | 85.7% |
| Leonberger | 11 | 9 | 81.8% |
| Saint bernard | 9 | 7 | 77.8% |
| Yorkshire terrier | 7 | 5 | 71.4% |
| Scottish terrier | 9 | 6 | 66.7% |
| Basset hound | 8 | 5 | 62.5% |
| Chihuahua | 8 | 5 | 62.5% |
| Japanese chin | 8 | 5 | 62.5% |
| Miniature pinscher | 10 | 6 | 60.0% |
| Boxer | 7 | 4 | 57.1% |
| Great pyrenees | 4 | 2 | 50.0% |
| Staffordshire bull terrier | 9 | 4 | 44.4% |
| Newfoundland | 6 | 2 | 33.3% |
| English cocker spaniel | 7 | 2 | 28.6% |
| American pit bull terrier | 5 | 1 | 20.0% |
| English setter | 6 | 1 | 16.7% |
