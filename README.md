# Handoff Check

[简体中文](README.zh-CN.md)

A Python tool for handing off code between AI coding assistants, with no third-party dependencies. Pack the exact files the next AI needs into a clean ZIP archive, and let the receiving AI run the same tool to verify the bundle arrived intact.

## Pack and verify

Run these commands from the Handoff Check directory:

```bash
python3 handoff.py pack handoff.zip --file README.md
python3 handoff.py verify handoff.zip
```

Requires Python 3.11 or newer. On Windows, swap `python3` for `py -3`.

## Pack files from another project

Point `--root` at your project folder and repeat `--file` for each file you want to include:

```bash
python3 handoff.py pack project-handoff.zip --root /path/to/your/project --file src/main.py --file pyproject.toml
```

If a ZIP archive with that name already exists, pick a different output filename.

## File lists and test logs

- [Attach test logs](docs/workflow.md)
- [Pack from a file list](docs/reference.md#pack-from-a-file-list): put one path per line in a text file instead of repeating `--file`.

[MIT License](LICENSE)
