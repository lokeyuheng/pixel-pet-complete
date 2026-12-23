# Segmentation results (Oxford-IIIT Pet)

200 photos (100 cats, 100 dogs), mean ± standard deviation.

| Method | Variant | IoU | Dice | MAE | Time (ms) | Colour ΔE |
| --- | --- | --- | --- | --- | --- | --- |
| centre crop | - | - | - | - | 0 ± 0 | 22.0 ± 25.7 |
| GrabCut | raw | 0.692 ± 0.288 | 0.773 ± 0.265 | 0.150 ± 0.180 | 551 ± 393 | 15.3 ± 22.2 |
| GrabCut | +cleanup | 0.698 ± 0.291 | 0.777 ± 0.267 | 0.148 ± 0.181 | 551 ± 393 | 14.5 ± 21.6 |
| U²-Net | raw | 0.856 ± 0.226 | 0.901 ± 0.182 | 0.069 ± 0.134 | 152 ± 34 | 11.8 ± 20.3 |
| U²-Net | +cleanup | 0.838 ± 0.234 | 0.889 ± 0.186 | 0.088 ± 0.149 | 152 ± 34 | 10.5 ± 19.3 |
| IS-Net | raw | 0.886 ± 0.188 | 0.926 ± 0.143 | 0.058 ± 0.113 | 380 ± 43 | 8.2 ± 16.7 |
| IS-Net | +cleanup | 0.866 ± 0.199 | 0.912 ± 0.151 | 0.070 ± 0.127 | 380 ± 43 | 9.5 ± 18.7 |
| BiRefNet | raw | 0.967 ± 0.109 | 0.978 ± 0.090 | 0.017 ± 0.080 | 238 ± 91 | 5.3 ± 12.2 |
| BiRefNet | +cleanup | 0.943 ± 0.129 | 0.964 ± 0.099 | 0.036 ± 0.100 | 238 ± 91 | 7.8 ± 15.6 |

IoU by species (cleaned): GrabCut: cats 0.680 / dogs 0.717, U²-Net: cats 0.797 / dogs 0.880, IS-Net: cats 0.832 / dogs 0.899, BiRefNet: cats 0.938 / dogs 0.948