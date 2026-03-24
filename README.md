# Defang

![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)
![Version](https://img.shields.io/badge/Version-1.2.0-orange?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3.10+-blue?style=for-the-badge&logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey?style=for-the-badge)

A Python CLI tool to **defang** (obfuscate) domains, URLs, FTP links, IPv4, and IPv6 addresses for safe sharing in cybersecurity reports, threat intelligence feeds, and incident communications.

> **Runs 100% offline** — no network connections, no external dependencies, no data stored.

---

## Description

Security analysts frequently need to share indicators of compromise (IOCs) — URLs, domains, and IP addresses — without risk of accidental clicks or automated link resolution. **Defang** neutralises these indicators by wrapping critical characters in brackets, making them inert while preserving readability.

This tool accepts input via CLI arguments, CSV files, or text files, auto-detects each value's type, applies the correct defanging rules, and outputs results to stdout, a text file, or a markdown report grouped by IOC type.

---

## Features

| Feature | Details |
| --- | --- |
| **Domain defanging** | Wraps all dots -> `[.]` in domains and subdomains |
| **URL defanging** | Neutralises scheme (`hxxp`/`hxxps`), separator (`[://]`), host dots, path dots, query `[?]` and `[=]` |
| **FTP defanging** | Neutralises scheme (`fxp`), separator (`[://]`), host dots, path dots |
| **IPv4 defanging** | Wraps dots -> `[.]` in dotted-decimal addresses |
| **IPv6 defanging** | Wraps colons -> `[:]` and double-colons -> `[::]` (full, shortened, localhost, link-local) |
| **Auto-detection** | Automatically identifies input type (URL -> FTP -> IPv4 -> IPv6 -> Domain) |
| **Multiple input sources** | CLI comma-separated values, `.csv` files, `.txt` files |
| **Multiple output modes** | `stdio` (default), `.txt` file (defanged values only), `.md` grouped report |
| **Default output dirs** | Auto-created `output/text/` and `output/markdown/` for file output |
| **Verbose mode** | Timestamped logs, error details, progress bar with percentage |
| **Light mode** | Progress bar only — minimal output |
| **Pure stdlib** | Zero external dependencies — uses only Python standard library |
| **Input validation** | Regex-based validation for all types; invalid inputs are skipped with warnings |
| **Security-first** | No network access, no data storage, no code execution from input |

---

## Installation

No installation required. Clone or copy the `defang/` directory and run directly:

```bash
python -m defang --help
```

**Requires Python 3.10+** (uses `str | None` union type syntax).

---

## Usage

```console
python -m defang [OPTIONS]

Input:
  --input FILE          Input CSV (.csv) or text (.txt) file
  --values "a,b,c"      Comma-separated values to defang

Output:
  --output-mode {stdio,txt,md}   Output mode (default: stdio)
  --output-file FILE             Output filename or path (optional)

Display:
  --verbose             Show errors, process flow, and progress bar
  --light               Show progress bar only

Other:
  --version             Show version and exit
  -h, --help            Show help and exit
```

If no arguments are provided, the help message is displayed.

---

## Usage Examples

### Defang values from the command line

```bash
python -m defang --values "google.com,192.168.1.254,https://example.com"
```

Output:

```console
google.com  -->  google[.]com  (domain)
192.168.1.254  -->  192[.]168[.]1[.]254  (ipv4)
https://example.com  -->  hxxps[://]example[.]com  (url)
```

### Defang FTP links

```bash
python -m defang --values "ftp://files.domain.com/config.json"
```

Output:

```console
ftp://files.domain.com/config.json  -->  fxp[://]files[.]domain[.]com/config[.]json  (ftp)
```

### Defang values from a CSV file with verbose output

```bash
python -m defang --input iocs.csv --verbose
```

### Export results to a text file (defanged values only)

```bash
python -m defang --input iocs.txt --output-mode txt --output-file results.txt
```

### Export results to a markdown report (grouped by IOC type)

```bash
python -m defang --input iocs.txt --output-mode md --output-file results.md
```

### Default output (auto-generated filename and directory)

```bash
python -m defang --values "google.com" --output-mode md
```

Saves to `output/markdown/results_YYYYMMDD_HHMM.md` automatically.

### Mixed input with light mode (progress bar only)

```bash
python -m defang --values "chat.google.com,::1,fe80::1,http://evil.com/path?q=x" --light
```

---

## Defang Rules

| Type | Original | Defanged |
| --- | --- | --- |
| Domain | `google.com` | `google[.]com` |
| Subdomain | `chat.google.com` | `chat[.]google[.]com` |
| HTTP URL | `http://www.google.com` | `hxxp[://]www[.]google[.]com` |
| HTTPS URL | `https://www.google.com` | `hxxps[://]www[.]google[.]com` |
| Full URL (path) | `https://console.wordpress.com/wp-admin.php` | `hxxps[://]console[.]wordpress[.]com/wp-admin[.]php` |
| Full URL (query) | `http://www.google.com/search?q=test&esv=abc` | `hxxp[://]www[.]google[.]com/search[?]q[=]test&esv[=]abc` |
| FTP URL | `ftp://files.domain.com/config.json` | `fxp[://]files[.]domain[.]com/config[.]json` |
| IPv4 | `192.168.1.254` | `192[.]168[.]1[.]254` |
| IPv6 (full) | `2001:0db8:0001:0000:0000:0ab9:C0A8:0102` | `2001[:]0db8[:]0001[:]0000[:]0000[:]0ab9[:]C0A8[:]0102` |
| IPv6 (short) | `2001:db8:1::ab9:C0A8:102` | `2001[:]db8[:]1[::]ab9[:]C0A8[:]102` |
| IPv6 (localhost) | `::1` | `[::]1` |
| IPv6 (link-local) | `fe80::1` | `fe80[::]1` |

---

## Output Formats

### stdio (default)

Prints each result with original, defanged value, and type.

### Text file (`--output-mode txt`)

Writes **only** the defanged values, one per line. No headers, labels, or metadata.

### Markdown file (`--output-mode md`)

Writes a structured IOC report:

- **H1**: `IOC OBFUSCATION YYYY-MM-DD HH:MM UTC-N`
- **H2 sections**: IP ADDRESSES (v4), IP ADDRESSES (v6), URLS, Domains, FTP
- Defanged values listed under each section

### Default Output Directories

When `--output-file` is omitted or only a filename is provided (no path), files are saved to:

| Mode | Default Directory | Default Filename |
| --- | --- | --- |
| `txt` | `output/text/` | `results_YYYYMMDD_HHMM.txt` |
| `md` | `output/markdown/` | `results_YYYYMMDD_HHMM.md` |

- **Full/relative path** (e.g. `./reports/out.md`) -- used as-is
- **Bare filename** (e.g. `myfile.md`) -- saved to the default directory
- **No `--output-file`** -- auto-generated filename in the default directory

Directories are auto-created on first use and excluded from version control via `.gitignore`.

---

## Changelog

See [CHANGELOG.md](CHANGELOG.md) for a full list of version changes. This project follows [Semantic Versioning](https://semver.org/).

---

## License

This project is licensed under the **MIT License**. See [LICENSE.txt](LICENSE.txt) for full details.

```text
MIT License -- Copyright (c) 2026 Isaac Gabriel Gozzo Rinkevicius
```
