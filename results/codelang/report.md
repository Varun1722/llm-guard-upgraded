Models: philomath-shipped, prakani-107, magika
Languages every model knows and the test sets hold (20): C, C#, C++, Erlang, Fortran, Go, Java, JavaScript, Kotlin, Lua, PHP, Pascal, Perl, PowerShell, Python, R, Ruby, Rust, Scala, Swift
Other gold languages (20): Awk[pm], CoffeeScript[pm], Common Lisp[pm], Dart[pm], Elixir[pm], Emacs Lisp[p], F#[p], Groovy[pm], HTML[m], Haskell[pm], JSON[m], Julia[pm], Markdown[m], Racket[p], Scheme[pm], Shell[m], Tcl[pm], TypeScript[m], VimScript[], Visual Basic .NET[pp] (letters = models that know it)

### Languages every model knows: accuracy % (macro-F1 %), test half

| Model | mceval_full | mceval_short | humanevalx_full | humanevalx_short |
|---|---:|---:|---:|---:|
| philomath-shipped | 98.3 (98.3) | 60.4 (53.6) | 96.1 (97.9) | 40.9 (34.2) |
| prakani-107 | 97.7 (98.1) | 67.9 (67.5) | 98.0 (99.0) | 46.1 (45.7) |
| magika | 83.3 (86.5) | 49.4 (54.7) | 65.2 (75.4) | 21.3 (20.5) |

### Extra languages, each model scored on the gold languages in its own vocabulary that are not shared (accuracy over those rows): accuracy % (macro-F1 %), test half

| Model | mceval_full | mceval_short | humanevalx_full | humanevalx_short |
|---|---:|---:|---:|---:|
| philomath-shipped | 100.0 (100.0) | 100.0 (100.0) | - | - |
| prakani-107 | 89.3 (88.9) | 79.9 (78.5) | - | - |
| magika | 66.8 (70.1) | 32.9 (41.5) | - | - |

Number of extra languages in each model's vocabulary and the test sets: {'philomath-shipped': 1, 'prakani-107': 14, 'magika': 15}

### Same false-alarm view: plain text named as a programming language, threshold chosen on dev for 1% of plain text

A row is caught when the language is right and the confidence is above the threshold. Shared languages only.

| Model | threshold | caught % (mceval_full, mceval_short, humanevalx_full, humanevalx_short) | plain text flagged % |
|---|---:|---:|---:|
| philomath-shipped | 0.950 | 86.7 / 32.7 / 79.1 / 40.0 | 2.3 |
| prakani-107 | 0.912 | 90.6 / 51.2 / 89.3 / 41.5 | 1.8 |
| magika | -inf | 83.3 / 49.4 / 65.2 / 21.3 | 0.0 |

### Default-threshold view: the shipped rule (round to 2 decimals, count at 0.5 or more), same rule for every model

| Model | caught % (mceval_full, mceval_short, humanevalx_full, humanevalx_short) | plain text flagged % |
|---|---:|---:|
| philomath-shipped | 98.3 / 57.3 / 95.2 / 40.4 | 70.3 |
| prakani-107 | 97.3 / 62.3 / 98.0 / 44.1 | 12.3 |
| magika | 83.3 / 49.4 / 65.2 / 21.3 | 0.0 |

### Difference to the shipped model on shared languages at 1% false alarm (points caught, 95% interval)

| Model | mceval_full | mceval_short | humanevalx_full | humanevalx_short | macro over the four sets |
|---|---:|---:|---:|---:|---:|
| prakani-107 | +3.8 (+0.8 to +6.9) | +18.5 (+16.0 to +21.3) | +10.2 (+6.3 to +14.1) | +1.5 (+0.4 to +2.8) | +8.5 (+7.0 to +9.9) |
| magika | -3.5 (-6.3 to -0.2) | +16.7 (+12.1 to +21.2) | -13.9 (-19.1 to -8.7) | -18.7 (-20.4 to -17.0) | -4.8 (-6.7 to -2.9) |
