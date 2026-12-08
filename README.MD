0AD SKELETON GENERATOR
======================

[![CI](https://github.com/StanleySweet/0AD-Skeleton-Generator/actions/workflows/ci.yml/badge.svg)](https://github.com/StanleySweet/0AD-Skeleton-Generator/actions/workflows/ci.yml)

A .DAE file parser to extract the skeleton in 0AD XML file format, written in Python.

REQUIREMENTS
============

Python 3.9 or above.

USAGE
=====

Drop the .dae files in the `input` folder and run:

```sh
python3 ./skeleton_generator.py
```

One skeleton file per armature is written to the `output` folder, named after the armature. Be careful, if you have two armatures with the same name they will get overwritten.

Options:

- `--input DIR`: folder with the .dae files (default: `input`).
- `--output DIR`: folder for the skeleton .xml files (default: `output`).
- `--weighted-only`: only export joints that deform the mesh or carry a prop point (a `prop-` or `prop_` child), plus their parents. The skeleton then depends on the mesh, so generate it from the model, not from an animation-only export, and use the same file for the model and all its animations.

The script exits with code 1 if any file was skipped.

From Blender or another script, call `generate_skeletons(input_dir, output_dir, weighted_only=False)`.

WHAT THE OUTPUT MATCHES IN THE ENGINE
=====================================

- Bone names are written the way FCollada stores them: `.` and every character outside `[A-Za-z0-9_-]` become `_` (so `Leg.L` becomes `Leg_L`), and a first character that is not a letter becomes `_`.
- Nodes named `prop-*` or `prop_*` are prop points and are not exported as bones.
- With a single root bone, it is the skeleton identifier. With several root bones, the armature node is used instead.
- By default every joint is exported, so one rig always gives the same bone IDs.

CHECKS
======

Warnings (the file is still generated), same as `source/tools/entity/validate_dae.py`:

- a controller that is not a `<skin>` (for example `<morph>`);
- vertices with no weight and no bone assigned.

Errors (the file is skipped):

- more than 191 bones (the engine allows 192 including the model root);
- no joints, or more than one armature in the file (a copy of the same armature, with the same joints, is used once);
- several root joints without a parent node.

TESTS
=====

Gherkin scenarios (behave) in `tests/features`, with 100% line and branch coverage of `skeleton_generator.py`:

```sh
pip install -r tests/requirements.txt
tests/run.sh
```

LICENSE
=======

See the license file.
