# Truss solver

A compact rewrite of the 2D truss structure solver from the book
*Hardcore Programming for Mechanical Engineers* by Angel Sola Orbaiceta.
Same results, in four files and no dependencies.

```bash
python3 truss.py < examples/truss.txt
```

This writes `result.txt` (text report) and `result.svg` (diagram) to the current folder.
Options: `--scale`, `--disp-scale`, `--load-scale`, `--no-draw-original`.

| File | Contents |
|---|---|
| `geometry.py` | Point, Vector, Segment, affine transforms |
| `structure.py` | Parsing, model, stiffness-method solver |
| `output.py` | Text report and SVG diagram |
| `truss.py` | Command-line entry point |
