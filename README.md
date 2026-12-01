This was a personal project of mine that I had Claude rewrite. I was originally using selenium to find the input box of the website and pasting the input in there, but Claude found the JSON endpoint that the box actually sends to, which was a great improvement. I also had it create its own estimation of the site's algorithm, and a much nicer HTML user interface. The most interesting part of this project to me is that we can optimize for the site's algorithm without actually knowing anything about how it works, just how highly it scores the output.

# The DARWIQ Manifesto

Evolution is a fascinating natural process where reproducing organisms will become optimally fit for an environment over time, without any deliberate intention of doing so at all. Even really stupid environments.

It's an amazing phenomenon, and one that we can exploit to offload optimization work to nature in some cases. For example, there's a silly website that will let you paste in any bit of text, and from that, it will "estimate the writer's IQ" using some stupid algorithm they've cooked up. I don't have access to this algorithm, but what I can do is paste in as many different passages as I'd like, and record the "IQ" it spits back out at me. So naturally, I retroactively put in this explanation I just wrote, and use a basic genetic crossover algorithm to paste the words around a bunch of different random ways, creating 9 unique passages from the same material. These are all fed into the website and the top 4 based on "IQ" are used as the basis for the next generation. Over generations, this allows me to optimize the passage for "IQ score", even though whatever algorithm they're using to determine that is entirely unknown to me. I'm sure you've noticed that what you've just read is the work of a babbling moron, so let's see how my algorithm can improve it:

BEST IN POPULATION -- IQ 182 -- LEN 888 -- GENERATION 48

"I think evolution quick to nature don't have exploit to offload optimization graph don't a of a graph generated to nature in some cases. a don't a of a graph generated to nature in generated of to offload optimization graph don't a of a graph generated to nature in some cases. a don't a of a graph generated to nature in generated of to example, offload optimization work graph some cases. a to example, example, offload optimization work genetic don't offload screenshot don't have exploit graph generated of a graph some cases. a to example, example, offload optimization work genetic don't offload some don't have exploit don't have exploit work genetic don't offload screenshot don't have exploit graph generated of a graph some cases. a to example, example, offload optimization work genetic don't offload some don't have exploit to example, have exploit to access to this algorithm"

That's better.

We plateaued at ~182. We can observe some of the phrases and words the algorithm found smart: "exploit", "graph generated", "offload optimization", and so on. The more times these happened to be sliced in, the better fit it was - regardless of grammatical correctness, or the passage even making any sense at all. It also seems like we've had total "IQ" extinction, with the acronym being completely obliterated from the gene pool - despite being littered all over my original post.

The approach I'm using can fall victim to local maximums, where the the entire population can cut off a passage that could later be used to optimize further and have no way of recreating it. Theoretically if I made the crossover algorithm slice by letter rather than word, we could spontaneously "mutate" valid words - albeit, very rarely. Even that, however, is susceptible to the extinction of any letter - which could prevent certain words from ever being spelled again. A better algorithm would introduce novel populations at plateaus to stop the evolutionary process from stagnating.


# D.A.R.W.I.Q.

A genetic algorithm that breeds text passages toward a higher "IQ" as estimated by
[writingtoiq.com](https://www.writingtoiq.com). Each generation, passages are scored,
the best are kept, and the rest are replaced by children made by splicing word runs
from two parents. The supposed connection between the input and measured IQ isn't 
necessarily obvious.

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

`--offline` uses a rough stand-in score (see "Calibration" below) for
testing; it is not a real IQ estimate.

Run the tests with `python -m unittest discover tests`.

## Browser version

`docs/index.html` is a single-file web page: paste a passage and watch the progress bar and status
updates while the genetic algorithm mangles it.

- **Hosted on GitHub Pages** (repo Settings, Pages, deploy from branch, folder `/docs`): runs entirely in
  the browser with the offline stand-in score. It is *not* connected to writingtoiq.com, and says so on the page.
- **Locally with real scores:** `python server.py` then open http://127.0.0.1:8000. The same page detects the
  local server and scores every passage with writingtoiq.com (one request per second, so use 5 to 20 rounds).
  `python server.py --offline` serves the page with the stand-in scorer. It only listens on localhost.

## Calibration against the real site

`calibration/trials*.csv` holds about 250 passages scored by writingtoiq.com (text, site score, stand-in score).
What the trials showed:

- Only the set of distinct words matters: word order, repeating words, and repeating the whole passage all leave the score unchanged.
- Fewer than about 30 distinct words is rejected ("not enough data" or "text too short"). Passages made only of very common words are also rejected, and words the site doesn't know seem to be ignored.
- Longer words and mid-frequency words scored higher in controlled tests, but a model using word frequency and length fitted to the data did no better than guessing the average (about 28 points of error). The site's per-word values remain unknown, so the stand-in copies the rules but its numbers are only rough. Use `python server.py` for real scores.
