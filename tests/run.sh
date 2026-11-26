#!/bin/sh
# Run the Gherkin tests with line and branch coverage; fails below 100%.
cd "$(dirname "$0")/.." || exit 1
python3 -m coverage run --branch --include=skeleton_generator.py -m behave tests/features || exit 1
python3 -m coverage report -m --fail-under=100
