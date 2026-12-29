Models: papluca-shipped, horizon-small, commonlingua, fasttext-176, glotlid-v4, glotlid-v4-small, lingua | sets: massive, short, sib200, wili | half: test unless stated

### 20 known languages: accuracy % / macro-F1 %

| Model | massive | short | sib200 | wili |
|---|---:|---:|---:|---:|
| papluca-shipped | 97.4 / 97.7 | 87.4 / 86.1 | 100.0 / 100.0 | 97.3 / 97.4 |
| horizon-small | 94.5 / 96.8 | 83.7 / 88.4 | 100.0 / 100.0 | 95.1 / 97.5 |
| commonlingua | 76.0 / 83.5 | 51.4 / 59.0 | 95.8 / 97.5 | 97.0 / 97.6 |
| fasttext-176 | 96.2 / 96.7 | 86.6 / 87.0 | 100.0 / 100.0 | 97.7 / 98.3 |
| glotlid-v4 | 95.8 / 97.4 | 85.1 / 88.9 | 100.0 / 100.0 | 97.3 / 97.5 |
| glotlid-v4-small | 93.3 / 96.3 | 80.3 / 85.7 | 100.0 / 100.0 | 96.6 / 97.2 |
| lingua | 96.6 / 97.7 | 87.1 / 88.5 | 100.0 / 100.0 | 96.6 / 97.1 |

### Indian languages: accuracy % / macro-F1 %

| Model | massive | short | sib200 | wili |
|---|---:|---:|---:|---:|
| papluca-shipped | 28.5 / 17.1 | 22.7 / 6.1 | 13.8 / 5.1 | 9.6 / 3.5 |
| horizon-small | 97.8 / 98.8 | 89.6 / 87.4 | 99.5 / 99.7 | 98.5 / 99.1 |
| commonlingua | 91.1 / 94.9 | 71.2 / 69.9 | 96.4 / 96.3 | 97.0 / 97.8 |
| fasttext-176 | 98.9 / 99.5 | 85.9 / 79.4 | 87.2 / 84.9 | 88.9 / 87.5 |
| glotlid-v4 | 100.0 / 100.0 | 89.6 / 86.0 | 99.0 / 98.9 | 96.3 / 97.3 |
| glotlid-v4-small | 97.8 / 98.8 | 89.0 / 83.7 | 98.0 / 97.9 | 96.3 / 97.3 |
| lingua | 70.4 / 70.5 | 59.5 / 43.8 | 51.0 / 43.2 | 43.7 / 38.6 |

### other languages (unknown to papluca): accuracy % / macro-F1 %

| Model | massive | short | sib200 | wili |
|---|---:|---:|---:|---:|
| papluca-shipped | 0.0 / 0.0 | 0.0 / 0.0 | 0.0 / 0.0 | 0.0 / 0.0 |
| horizon-small | 94.3 / 95.9 | 78.0 / 82.2 | 98.3 / 98.6 | 97.3 / 98.1 |
| commonlingua | 70.7 / 79.2 | 48.1 / 55.5 | 94.3 / 94.9 | 93.9 / 95.2 |
| fasttext-176 | 88.7 / 91.1 | 66.5 / 67.7 | 87.9 / 88.7 | 93.9 / 93.4 |
| glotlid-v4 | 96.3 / 97.2 | 85.8 / 90.4 | 99.0 / 99.1 | 96.8 / 97.7 |
| glotlid-v4-small | 91.0 / 93.1 | 75.2 / 80.9 | 96.1 / 96.8 | 96.2 / 97.2 |
| lingua | 79.0 / 78.3 | 70.5 / 69.5 | 79.4 / 75.9 | 77.3 / 73.6 |

### The seven deciding languages (en de fr es it pt nl): accuracy % by text length in characters, sets sib200+massive+short

| Model | <20 | 20-59 | 60+ | all |
|---|---:|---:|---:|---:|
| papluca-shipped | 79.6 | 98.1 | 100.0 | 93.3 |
| horizon-small | 76.6 | 91.2 | 99.4 | 89.8 |
| commonlingua | 28.5 | 57.2 | 95.2 | 62.3 |
| fasttext-176 | 83.9 | 97.5 | 100.0 | 94.4 |
| glotlid-v4 | 84.7 | 97.5 | 100.0 | 94.6 |
| glotlid-v4-small | 83.9 | 97.5 | 100.0 | 94.4 |
| lingua | 83.9 | 96.9 | 100.0 | 94.2 |

### Accuracy % per language (test half, all sets pooled)

| Model | deu | eng | fra | ita | nld | por | spa | asm | ben | bho | guj | hin | kan | mai | mal | mar | nep | ori | pan | san | tam | tel | urd |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| papluca-shipped | 97 | 96 | 95 | 97 | 95 | 93 | 85 | 0 | 0 | 0 | 0 | 100 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 98 |
| horizon-small | 92 | 93 | 92 | 89 | 91 | 83 | 93 | 91 | 94 | 87 | 100 | 89 | 100 | 100 | 98 | 88 | 100 | 100 | 100 | 95 | 100 | 100 | 97 |
| commonlingua | 78 | 69 | 71 | 68 | 71 | 69 | 65 | 87 | 91 | 74 | 100 | 75 | 73 | 79 | 98 | 78 | 96 | 100 | 100 | 80 | 100 | 100 | 89 |
| fasttext-176 | 98 | 99 | 95 | 95 | 93 | 88 | 95 | 83 | 97 | 0 | 100 | 95 | 100 | 29 | 100 | 91 | 96 | 100 | 100 | 80 | 100 | 100 | 92 |
| glotlid-v4 | 92 | 98 | 97 | 95 | 98 | 92 | 94 | 87 | 96 | 74 | 100 | 95 | 100 | 89 | 98 | 94 | 96 | 100 | 100 | 95 | 100 | 100 | 98 |
| glotlid-v4-small | 93 | 99 | 98 | 95 | 92 | 93 | 91 | 87 | 94 | 70 | 100 | 92 | 98 | 86 | 100 | 97 | 96 | 97 | 100 | 90 | 100 | 100 | 97 |
| lingua | 97 | 93 | 97 | 94 | 96 | 91 | 93 | 0 | 96 | 0 | 100 | 90 | 0 | 0 | 0 | 84 | 0 | 0 | 100 | 0 | 100 | 100 | 98 |

### What each model says about languages it was not built for ('other languages', test half, all sets): ten most common answers

- papluca-shipped: urd 20%, bul 13%, swa 10%, tur 10%, rus 9%, ell 6%, tha 6%, ara 5%, nld 4%, pol 3%
- horizon-small: ron 3%, amh 3%, fin 3%, kat 3%, kor 3%, hye 3%, nob 3%, heb 3%, dan 3%, fas 3%
- commonlingua: nor 3%, kor 3%, kat 3%, amh 3%, heb 3%, hye 3%, mya 2%, sqi 2%, khm 2%, fas 2%
- fasttext-176: ind 5%, amh 3%, eng 3%, fin 3%, kat 3%, kor 3%, hye 3%, tgl 3%, nob 3%, heb 3%
- glotlid-v4: amh 3%, ind 3%, fin 3%, ron 3%, kat 3%, kor 3%, nob 3%, slv 3%, heb 3%, hye 3%
- glotlid-v4-small: ind 4%, nob 3%, amh 3%, fin 3%, kat 3%, slv 3%, heb 3%, kor 3%, ron 3%, fas 3%
- lingua: afr 6%, lat 5%, ind 4%, msa 4%, tgl 3%, aze 3%, fin 3%, kat 3%, kor 3%, ron 3%

### Language scanner view: 'only the 7 deciding languages are allowed'. Flag a text when the top label is another language with confidence above t.
Threshold at 1% false alarm: chosen on dev (allowed-language texts of sib200, massive, short). Default: t = 0.6, LLM Guard's value.

| Model | threshold at 1% | caught % at 1% | allowed text flagged % at 1% | caught % at 0.6 | allowed text flagged % at 0.6 |
|---|---:|---:|---:|---:|---:|
| papluca-shipped | 0.508 | 56.1 | 1.7 | 51.6 | 1.5 |
| horizon-small | 0.859 | 85.5 | 0.7 | 91.7 | 1.7 |
| commonlingua | 0.982 | 53.5 | 0.5 | 84.6 | 13.9 |
| fasttext-176 | 0.235 | 92.9 | 1.4 | 83.1 | 0.5 |
| glotlid-v4 | 0.742 | 90.6 | 0.2 | 94.0 | 0.2 |
| glotlid-v4-small | 0.571 | 87.7 | 0.0 | 86.5 | 0.0 |
| lingua | 0.254 | 85.7 | 0.9 | 75.2 | 0.0 |

### Difference to the shipped model, test half, macro over sib200, massive, short (points, 95% interval)

| Model | accuracy on the 7 languages | caught at 1% false alarm | allowed text flagged at 1% |
|---|---:|---:|---:|
| horizon-small | -3.3 (-6.1 to -0.3) | +29.4 (+27.2 to +31.6) | -1.0 (-2.7 to +0.5) |
| commonlingua | -31.1 (-35.3 to -27.1) | -2.6 (-4.9 to -0.2) | -1.2 (-2.8 to +0.2) |
| fasttext-176 | +1.3 (-1.3 to +3.8) | +36.8 (+34.8 to +38.8) | -0.3 (-2.1 to +1.3) |
| glotlid-v4 | +1.5 (-0.6 to +3.6) | +34.5 (+32.4 to +36.6) | -1.5 (-3.1 to -0.2) |
| glotlid-v4-small | +1.3 (-1.1 to +3.6) | +31.6 (+29.5 to +33.7) | -1.7 (-3.2 to -0.5) |
| lingua | +1.1 (-1.3 to +3.6) | +29.6 (+27.4 to +31.8) | -0.8 (-2.5 to +0.7) |
