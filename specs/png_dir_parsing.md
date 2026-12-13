# parse_png_dir

parse input directory into dictionary where keys are tuples of timestamp and filter name and values are list of filenames

1. Inputs

The parameter should be a list of string filenames

This is an example filename: 2026-03-18-0236_9-Jupiter_656HIA_WV.png

The timestamp should be parsed from the beginning prefix which is of form YYYY-MM-DD-HHMM and the filter should be parsed from the three digits after the Jupiter_ substring


