# Changelog

All notable changes to this project will be documented in this file.

This project uses [Semantic Versioning](https://semver.org/). Only MAJOR and MINOR version changes are documented here. PATCH-level details can be found in commit messages.

---

## [1.2.0] - 2026-03-24

### Added

- Default output directories: `output/text/` and `output/markdown/` for file output
- Auto-generated filenames (`results_YYYYMMDD_HHMM.md`/`.txt`) when `--output-file` is omitted
- `resolve_output_path()` function for smart path resolution (bare filename, full path, or default)
- Resolved output path printed to stderr for file modes
- `output/` added to `.gitignore`

### Changed

- `--output-file` is now optional for `txt` and `md` output modes

---

## [1.1.0] - 2026-03-24

### Added

- FTP URL validation and defanging (`ftp://` -> `fxp[://]`)
- URL path dot defanging (e.g. `wp-admin.php` -> `wp-admin[.]php`)
- Markdown output: grouped IOC report with H1 timestamp and H2 type sections (IPv4, IPv6, URLs, Domains, FTP)

### Changed

- Text file output now writes defanged values only (no labels, types, or metadata)
- Markdown output format changed from table to type-grouped sections
- Updated README with FTP rules and new output format documentation

---

## [1.0.0] - 2026-03-24

### Added

- Core defanging for domains, subdomains, URLs (HTTP/HTTPS), IPv4, and IPv6
- CLI with `--verbose` (timestamped logs + progress bar) and `--light` (progress bar only) modes
- Input from CSV files, TXT files, or CLI comma-separated values
- Output to stdio, text file, or markdown file
- Auto-detection of input type (URL -> IPv4 -> IPv6 -> Domain)
- Regex-based validation for all input types
- IPv6 sentinel logic for safe `::` handling
- ASCII-only console output for Windows compatibility
- `README.md` with shields.io badges
- `LICENSE.txt` (MIT License)
- 50 unit tests
