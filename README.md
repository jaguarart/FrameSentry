# FrameSentry

A lightweight, read-only Python utility for validating numbered VFX render sequences before compositing or delivery.

Early prototype developed with AI assistance. Real-world adoption and production reliability have not yet been established.

## Quick start

Requires Python 3.9 or newer, with no third-party dependencies.

```sh
python framesentry.py "C:/renders/shot01"
python framesentry.py "C:/renders" --recursive --start 1 --end 120 --json
python -m unittest -v
```

Checks missing frame ranges, duplicate numbers, inconsistent zero padding, zero-byte files and frames outside an optional expected range. Supports EXR, DPX, PNG, TIFF, JPEG, TGA and WebP. Never modifies render files.

Exit status: 0 for clean sequences, 1 for detected issues or no sequences, 2 for invalid input or filesystem errors.

## Limitations

Filename and file-size checks only; not an image decoder or a guarantee against corrupt images. Leading and trailing gaps require explicit range bounds. Run separately for shots with different expected ranges. Symlinked files and directories are skipped.

## Contributing

Feedback from real production workflows, reproducible examples and tested patches are welcome. Please use synthetic filenames rather than confidential production assets.

## License

MIT.
