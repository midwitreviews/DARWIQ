# D.A.R.W.I.Q.

A genetic algorithm that breeds text passages toward a higher "IQ" as estimated by
[writingtoiq.com](https://www.writingtoiq.com). Each generation, passages are scored,
the best are kept, and the rest are replaced by children made by splicing word runs
from two parents.

## Usage

```
pip install -r requirements.txt
python darwiq.py sample_passages.csv --offline -g 10   # offline stand-in scorer
python darwiq.py sample_passages.csv -g 5              # score with writingtoiq.com
```

Options: `--elite N`, `--delay SECONDS`, `--seed N`, `--plot`, `--history FILE`, `--best FILE`.
Outputs `history.csv` (per-generation stats) and `best.txt` (best passage found).

## CSV format

One passage per row, first column, with an optional `passage` header. Quote passages
that contain commas (the csv module does this for you). Each passage needs at least
50 words and at most 3500 characters, the limits of the scoring site.

`--offline` uses a crude stand-in score (word length and vocabulary variety) for
testing; it is not a real IQ estimate.

Run the tests with `python -m unittest discover tests`.
