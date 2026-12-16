# Findings

Data: Zenodo 18603796 sound recordings (Android WAVs; iPhone files not used).
Taps cut automatically to 4096 samples at 16 kHz. All model splits are by fruit.

## Dataset caveats

- README states 189 fruit and about 378 files; found 281 files per phone, 175 fruit numbers in the metadata.
- `metadata.csv` has 516 rows for 281 files.
- 62 of 281 files have an original recording code that disagrees with the ripeness label.
- Tap detector finds a median of 27 taps per file; 18 expected. Not checked by ear.
- Taps come in triplets (about 0.8 s apart), 8-11 triplets per file. The fruit side cannot be identified.

## Ripeness labels (3 classes): no usable model

| Model | Accuracy | Recall unripe / ripe / overripe |
|---|---|---|
| Always unripe | 0.60 | 1.00 / 0 / 0 |
| Centroid band | 0.24 | 0.04 / 0.97 / 0.00 |
| 48 log bands + logistic regression | 0.47 | 0.41 / 0.55 / 0.55 |
| Tiny CNN (STFT input) | 0.40 | 0.29 / 0.52 / 0.61 |

## Measured firmness: real signal

Spearman correlation, held-out fruit. "Matched" = recorded state equals the fruit's measured class.

| Model | per tap, all | per tap, matched | per fruit, matched |
|---|---|---|---|
| Centroid | 0.35 | 0.52 | 0.58 |
| 48 log bands + ridge | 0.47 | 0.63 | 0.74 |
| Tiny CNN | 0.48 | 0.64 | 0.72 |

Firm (firmness > 2, a threshold chosen here) versus soft, AUC per fruit, matched:
centroid 0.83, ridge 0.91, CNN 0.89. Among soft fruit only, correlation drops to 0.33-0.50.

## Which features

- Soft fruit has more energy at 200-400 Hz, firm fruit above 600 Hz; crossover near 500-600 Hz.
- log10(E 600-4000 / E 200-400): AUC 0.82 per tap, 0.83 per fruit. Threshold 0.31 (picked on the same data).
- Decay rate: real but weak (AUC 0.56-0.64 per band). Not worth implementing.

## Limits

One farm, one season, phone microphones, rubber-tipped striker. Nothing has been validated on
the XIAO microphone. The matched subset was selected using the labels, so treat it as optimistic.

## Related work

- Sanwibhuk & Boonma, [Durian ripeness prediction through knocking sound](https://datascience.cmu.ac.th/storage/articles/47.pdf) (Chiang Mai University).
  Reports 99% accuracy; the fruit-level split is not stated and the data is not public.
- [kengkkun/Durian-ripeness-sound-regnization](https://github.com/kengkkun/Durian-ripeness-sound-regnization): Keras CNN weights, no audio, no license.
