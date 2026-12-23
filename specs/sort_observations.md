

# sort_obskeys

1. Objective

This function should take a list of tuple pairs of timestamps and filter numbers and sort them into collections based on filter ordering and timestamps.

2. Inputs

- filter_order:  A list of strings.
    This is the expected order of filter names in each observation if all files are present. There may be the same filter listed in separate positions in the filter order
- obs_list: a list of tuple pairs of a timestamp and a filter name. Sorted in ascending timestamp order. Timestamps should be unique


3. Outputs

A list of tuple lists where each individual list of tuples comprises one observation. Each observation may have multiple tuples missing, or even only one tuple. Each consecutive filter in an observation should be taken around 120 seconds apart. Use this expected time gap between consecutive filters and the filter order to determine which tuples belong together and when to start a new observation. Every tuple should belong to only one observation.

Missing filters should be interpreted as a gap in the sequence, so when intermediate filters are missing the difference of timestamps between consecutive tuples in a sequence will be greater. Filters could be missing at the beginning or the end of the sequence. 

If needed, assume that consecutive filters may be taken within 20 seconds of the expected 120 second time gap.

Expect that filters could appear multiple times in the file order and that they could be consecutive. Prefer matching the expected filter sequence over minimizing temporal differences, if you must choose between the two.

Ask me questions about anything that could materially affect the implementation. Do not silently make assumptions.

Output the code in python/sort_observations.py
