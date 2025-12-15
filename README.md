# Link Prediction Driven Data Perturbation

A framework for anonymizing social network graphs using link prediction-driven perturbation techniques and random perturbation.

## Installation

### Using [uv](https://docs.astral.sh/uv/getting-started/installation/) (recommended)

```bash
uv sync
```

### Using pip

1. Create and activate a virtual environment:
```bash
python3 -m venv venv
source venv/bin/activate
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

## Preprocessing

Before running experiments on Enron, download and preprocess the dataset:
```bash
python3 enron_preprocessor/preprocessing.py
```

## Running Experiments

### Single Experiment

```bash
python main.py --method <METHOD> --budget <BUDGETS> --dataset <PATH>
```

Arguments:
- `--method`: `deletion`, `addition`, `random`, or `targeted`
- `--budget`: budget fractions (e.g., `0.10 0.20 0.30`)
- `--dataset`: path to edge list file
- `--k`: k-anonymity threshold (default: 2)
- `--d`: distance parameter (default: 1)
- `--lp-method`: link prediction method, `aa` or `pa` (default: aa)
- `--delimiter`: edge list delimiter
- `--nodetype`: `int` or `str` (default: int)
- `--del-ratio`: deletion ratio for targeted method (default: 0.5)
- `--output-dir`: output directory (default: results)

Example:
```bash
python main.py --method targeted --budget 0.10 0.20 0.30 --dataset datasets/giant_component_enron_email_graph.edgelist
```

### Run All Experiments

```bash
chmod +x run_all_experiments.sh
./run_all_experiments.sh
```

This runs all methods on all datasets in `datasets/` with budgets from 0% to 100%. Edit the script to customize parameters. 
## Output

Results are saved to `results/` as CSV files containing:
- Anonymity metrics (unique nodes under dk-anonymity and vertex refinement queries)
- Utility metrics (avg degree, clustering coefficient, LCC fraction, diameter, avg path length)

Plots are automatically generated after experiments complete.

## Datasets

- [Enron Email](https://www.kaggle.com/datasets/wcukierski/enron-email-dataset)
- [ca-HepTh](https://snap.stanford.edu/data/ca-HepTh.html)
- [Facebook](https://snap.stanford.edu/data/ego-Facebook.html)
- [LastFM Asia](https://snap.stanford.edu/data/feather-lastfm-social.html)
- [Twitch MUSAE](https://snap.stanford.edu/data/twitch-social-networks.html)

## References

- [NetworkX](https://networkx.org/) 
- [pynauty](https://github.com/pdobsan/pynauty)
- [ANO-NET](https://github.com/RacheldeJong/ANONET)
- [d-k-anonymity](https://github.com/RacheldeJong/dkAnonymity)
- [Anonymizing Social Networks, Hay et Al.](https://doi.org/10.1201/9781420091502-c15)
