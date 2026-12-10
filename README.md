# knapsack-blitz-solver

Exact 0/1 knapsack solver in Python 3.13 (standard library only), written for
the make.fun "0/1 Knapsack Blitz" bounty.

## Usage

The program reads one test batch from `/input/<id>.in` (the only file in
`/input`) and writes its answers to `/output/<id>.out`. Standard input is
closed and standard output is not read.

```
python3 main.py
```

Input format: first line `T` (number of cases); per case a line with `N` and
`W`, then `N` lines each with weight and value. Output: `T` lines, one per
case, each the maximum total value of a set of items taken at most once with
total weight at most `W`.

## Method

Each case is solved exactly by the cheapest method its bounds allow:

- every usable item fits: sum of values;
- `n * W` small: DP over capacities;
- `n * total value` small: DP over values (minimum weight per value);
- `n <= 30`: meet in the middle;
- otherwise (not expected under the bounty bounds): Pareto-frontier DP.

Runs of identical items are collapsed by binary splitting, and the
meet-in-the-middle halves are Pareto-pruned. Fast bulk input parsing
(`map(int, data.split())`) and tight descending DP loops keep it quick.
