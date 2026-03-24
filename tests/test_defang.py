"""Unit tests for the defang tool -- covering all defang rules from the spec."""

import csv
import os
import subprocess
import sys
import tempfile
import unittest

# Adjust path so we can import the package directly
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from defang.defang import defang, defang_domain, defang_ftp, defang_ipv4, defang_ipv6, defang_url
from defang.validators import (
    detect_type,
    is_valid_domain,
    is_valid_ftp_url,
    is_valid_ipv4,
    is_valid_ipv6,
    is_valid_url,
)
from defang.errors import InvalidInputError
from defang.input_handler import load_input, parse_cli_values, read_csv, read_txt
from defang.output_handler import resolve_output_path, write_output, _DEFAULT_DIRS


# ======================================================================
# Validators
# ======================================================================

class TestValidators(unittest.TestCase):
    """Test regex-based validators."""

    # --- Domain ---
    def test_valid_domain(self):
        self.assertTrue(is_valid_domain("google.com"))

    def test_valid_subdomain(self):
        self.assertTrue(is_valid_domain("chat.google.com"))

    def test_invalid_domain_no_tld(self):
        self.assertFalse(is_valid_domain("localhost"))

    def test_invalid_domain_numeric_tld(self):
        self.assertFalse(is_valid_domain("test.123"))

    # --- URL ---
    def test_valid_http_url(self):
        self.assertTrue(is_valid_url("http://www.google.com"))

    def test_valid_https_url(self):
        self.assertTrue(is_valid_url("https://www.google.com"))

    def test_valid_full_url(self):
        self.assertTrue(is_valid_url("https://www.google.com/search?q=test&sca_esv=1b9fc756e6c3b46d"))

    def test_valid_url_with_path_extension(self):
        self.assertTrue(is_valid_url("https://console.wordpress.com/wp-admin.php"))

    def test_invalid_url_ftp(self):
        self.assertFalse(is_valid_url("ftp://files.example.com"))

    def test_invalid_url_plain_string(self):
        self.assertFalse(is_valid_url("not a url"))

    # --- FTP ---
    def test_valid_ftp_url(self):
        self.assertTrue(is_valid_ftp_url("ftp://files.domain.com/config.json"))

    def test_valid_ftp_url_no_path(self):
        self.assertTrue(is_valid_ftp_url("ftp://files.example.com"))

    def test_valid_ftp_url_with_ip(self):
        self.assertTrue(is_valid_ftp_url("ftp://192.168.1.10/config.json"))

    def test_invalid_ftp_http(self):
        self.assertFalse(is_valid_ftp_url("http://example.com"))

    def test_invalid_ftp_plain(self):
        self.assertFalse(is_valid_ftp_url("files.domain.com"))

    # --- IPv4 ---
    def test_valid_ipv4(self):
        self.assertTrue(is_valid_ipv4("192.168.1.254"))

    def test_invalid_ipv4_out_of_range(self):
        self.assertFalse(is_valid_ipv4("999.999.999.999"))

    def test_invalid_ipv4_too_few_octets(self):
        self.assertFalse(is_valid_ipv4("192.168.1"))

    # --- IPv6 ---
    def test_valid_ipv6_full(self):
        self.assertTrue(is_valid_ipv6("2001:0db8:0001:0000:0000:0ab9:C0A8:0102"))

    def test_valid_ipv6_shortened(self):
        self.assertTrue(is_valid_ipv6("2001:db8:1::ab9:C0A8:102"))

    def test_valid_ipv6_localhost(self):
        self.assertTrue(is_valid_ipv6("::1"))

    def test_valid_ipv6_link_local(self):
        self.assertTrue(is_valid_ipv6("fe80::1"))

    def test_invalid_ipv6(self):
        self.assertFalse(is_valid_ipv6("not:an:ipv6"))

    # --- Type detection ---
    def test_detect_url(self):
        self.assertEqual(detect_type("https://example.com"), "url")

    def test_detect_ftp(self):
        self.assertEqual(detect_type("ftp://files.domain.com/config.json"), "ftp")

    def test_detect_ipv4(self):
        self.assertEqual(detect_type("10.0.0.1"), "ipv4")

    def test_detect_ipv6(self):
        self.assertEqual(detect_type("::1"), "ipv6")

    def test_detect_domain(self):
        self.assertEqual(detect_type("example.com"), "domain")

    def test_detect_invalid(self):
        self.assertIsNone(detect_type("not_valid_at_all"))


# ======================================================================
# Defanging rules (all spec examples)
# ======================================================================

class TestDefangDomain(unittest.TestCase):
    def test_simple_domain(self):
        self.assertEqual(defang_domain("google.com"), "google[.]com")

    def test_subdomain(self):
        self.assertEqual(defang_domain("chat.google.com"), "chat[.]google[.]com")


class TestDefangURL(unittest.TestCase):
    def test_http_simple(self):
        self.assertEqual(
            defang_url("http://www.google.com"),
            "hxxp[://]www[.]google[.]com",
        )

    def test_https_simple(self):
        self.assertEqual(
            defang_url("https://www.google.com"),
            "hxxps[://]www[.]google[.]com",
        )

    def test_http_full(self):
        self.assertEqual(
            defang_url("http://www.google.com/search?q=test&sca_esv=1b9fc756e6c3b46d"),
            "hxxp[://]www[.]google[.]com/search[?]q[=]test&sca_esv[=]1b9fc756e6c3b46d",
        )

    def test_https_full(self):
        self.assertEqual(
            defang_url("https://www.google.com/search?q=test&sca_esv=1b9fc756e6c3b46d"),
            "hxxps[://]www[.]google[.]com/search[?]q[=]test&sca_esv[=]1b9fc756e6c3b46d",
        )

    def test_url_with_path_extension(self):
        """Dots in URL paths should also be defanged."""
        self.assertEqual(
            defang_url("https://console.wordpress.com/wp-admin.php"),
            "hxxps[://]console[.]wordpress[.]com/wp-admin[.]php",
        )

    def test_http_path_with_extension(self):
        self.assertEqual(
            defang_url("http://courtesydriving.co.za/js/wp-config-ini.php"),
            "hxxp[://]courtesydriving[.]co[.]za/js/wp-config-ini[.]php",
        )


class TestDefangFTP(unittest.TestCase):
    def test_ftp_with_ip(self):
        self.assertEqual(
            defang_ftp("ftp://192.168.1.10/config.json"),
            "fxp[://]192[.]168[.]1[.]10/config[.]json",
        )

    def test_ftp_with_domain(self):
        self.assertEqual(
            defang_ftp("ftp://files.cdn.com/texto.html"),
            "fxp[://]files[.]cdn[.]com/texto[.]html",
        )

    def test_ftp_with_domain_general(self):
        self.assertEqual(
            defang_ftp("ftp://files.domain.com/config.json"),
            "fxp[://]files[.]domain[.]com/config[.]json",
        )

    def test_ftp_no_path(self):
        """FTP URL without a path should be valid and defanged."""
        self.assertEqual(
            defang_ftp("ftp://files.example.com"),
            "fxp[://]files[.]example[.]com",
        )


class TestDefangIPv4(unittest.TestCase):
    def test_ipv4(self):
        self.assertEqual(defang_ipv4("192.168.1.254"), "192[.]168[.]1[.]254")


class TestDefangIPv6(unittest.TestCase):
    def test_full_ipv6(self):
        self.assertEqual(
            defang_ipv6("2001:0db8:0001:0000:0000:0ab9:C0A8:0102"),
            "2001[:]0db8[:]0001[:]0000[:]0000[:]0ab9[:]C0A8[:]0102",
        )

    def test_shortened_ipv6(self):
        self.assertEqual(
            defang_ipv6("2001:db8:1::ab9:C0A8:102"),
            "2001[:]db8[:]1[::]ab9[:]C0A8[:]102",
        )

    def test_localhost_ipv6(self):
        self.assertEqual(defang_ipv6("::1"), "[::]1")

    def test_link_local_ipv6(self):
        self.assertEqual(defang_ipv6("fe80::1"), "fe80[::]1")


# ======================================================================
# Auto-detect dispatcher
# ======================================================================

class TestDefangDispatcher(unittest.TestCase):
    def test_auto_domain(self):
        result, dtype = defang("google.com")
        self.assertEqual(result, "google[.]com")
        self.assertEqual(dtype, "domain")

    def test_auto_url(self):
        result, dtype = defang("https://example.com")
        self.assertEqual(dtype, "url")

    def test_auto_ftp(self):
        result, dtype = defang("ftp://files.domain.com/config.json")
        self.assertEqual(result, "fxp[://]files[.]domain[.]com/config[.]json")
        self.assertEqual(dtype, "ftp")

    def test_auto_ipv4(self):
        result, dtype = defang("10.0.0.1")
        self.assertEqual(result, "10[.]0[.]0[.]1")
        self.assertEqual(dtype, "ipv4")

    def test_auto_ipv6(self):
        result, dtype = defang("::1")
        self.assertEqual(result, "[::]1")
        self.assertEqual(dtype, "ipv6")

    def test_invalid_raises(self):
        with self.assertRaises(InvalidInputError):
            defang("not_valid")

    def test_invalid_ipv4_raises(self):
        with self.assertRaises(InvalidInputError):
            defang("999.999.999.999")


# ======================================================================
# Input handling
# ======================================================================

class TestInputHandler(unittest.TestCase):
    def test_parse_cli_values(self):
        result = parse_cli_values("google.com, 10.0.0.1, ::1")
        self.assertEqual(result, ["google.com", "10.0.0.1", "::1"])

    def test_read_txt(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8") as f:
            f.write("google.com\n192.168.1.1\n::1\n")
            f.flush()
            path = f.name
        try:
            result = read_txt(path)
            self.assertEqual(result, ["google.com", "192.168.1.1", "::1"])
        finally:
            os.unlink(path)

    def test_read_csv(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False, newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["google.com", "10.0.0.1"])
            writer.writerow(["https://example.com", "::1"])
            f.flush()
            path = f.name
        try:
            result = read_csv(path)
            self.assertEqual(result, ["google.com", "10.0.0.1", "https://example.com", "::1"])
        finally:
            os.unlink(path)

    def test_load_input_cli(self):
        result = load_input(cli_values="a.com,b.com")
        self.assertEqual(result, ["a.com", "b.com"])


# ======================================================================
# Output path resolution
# ======================================================================

class TestResolveOutputPath(unittest.TestCase):
    """Test resolve_output_path logic for default directories."""

    def test_bare_filename_md(self):
        """Bare filename goes to default markdown directory."""
        result = resolve_output_path("report.md", "md")
        self.assertEqual(result, os.path.join(_DEFAULT_DIRS["md"], "report.md"))

    def test_bare_filename_txt(self):
        """Bare filename goes to default text directory."""
        result = resolve_output_path("output.txt", "txt")
        self.assertEqual(result, os.path.join(_DEFAULT_DIRS["txt"], "output.txt"))

    def test_full_path_respected(self):
        """Path with directories is used as-is."""
        result = resolve_output_path("./reports/out.md", "md")
        self.assertEqual(result, "./reports/out.md")

    def test_relative_path_respected(self):
        """Relative path with subdirectory is used as-is."""
        result = resolve_output_path("sub/file.txt", "txt")
        self.assertEqual(result, "sub/file.txt")

    def test_none_generates_default(self):
        """None filepath generates a default filename in the default dir."""
        result = resolve_output_path(None, "md")
        self.assertTrue(result.startswith(_DEFAULT_DIRS["md"]))
        self.assertIn("results_", result)
        self.assertTrue(result.endswith(".md"))

    def test_none_generates_default_txt(self):
        result = resolve_output_path(None, "txt")
        self.assertTrue(result.startswith(_DEFAULT_DIRS["txt"]))
        self.assertIn("results_", result)
        self.assertTrue(result.endswith(".txt"))


# ======================================================================
# Output handling
# ======================================================================

class TestOutputHandler(unittest.TestCase):
    def _sample_results(self):
        return [
            {"original": "google.com", "defanged": "google[.]com", "type": "domain"},
            {"original": "10.0.0.1", "defanged": "10[.]0[.]0[.]1", "type": "ipv4"},
            {"original": "ftp://f.com/a.txt", "defanged": "fxp[://]f[.]com/a[.]txt", "type": "ftp"},
        ]

    def test_output_txt_defanged_only(self):
        """Text output must contain ONLY defanged values, one per line."""
        with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as f:
            path = f.name
        try:
            write_output(self._sample_results(), mode="txt", filepath=path)
            with open(path, encoding="utf-8") as fh:
                content = fh.read()
            lines = content.strip().split("\n")
            self.assertEqual(lines[0], "google[.]com")
            self.assertEqual(lines[1], "10[.]0[.]0[.]1")
            self.assertEqual(lines[2], "fxp[://]f[.]com/a[.]txt")
            self.assertEqual(len(lines), 3)
        finally:
            os.unlink(path)

    def test_output_markdown_grouped(self):
        """Markdown output must have H1 timestamp and H2 type sections."""
        with tempfile.NamedTemporaryFile(suffix=".md", delete=False) as f:
            path = f.name
        try:
            write_output(self._sample_results(), mode="md", filepath=path)
            with open(path, encoding="utf-8") as fh:
                content = fh.read()
            self.assertIn("# IOC OBFUSCATION", content)
            self.assertIn("## IP ADDRESSES (v4)", content)
            self.assertIn("## Domains", content)
            self.assertIn("## FTP", content)
            self.assertIn("google[.]com", content)
            self.assertIn("10[.]0[.]0[.]1", content)
            self.assertIn("fxp[://]f[.]com/a[.]txt", content)
        finally:
            os.unlink(path)

    def test_write_output_returns_path(self):
        """write_output must return the resolved path for file modes."""
        with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as f:
            path = f.name
        try:
            result = write_output(self._sample_results(), mode="txt", filepath=path)
            self.assertEqual(result, path)
        finally:
            os.unlink(path)

    def test_write_output_returns_none_stdio(self):
        """write_output must return None for stdio mode."""
        result = write_output(self._sample_results(), mode="stdio")
        self.assertIsNone(result)


# ======================================================================
# CLI integration
# ======================================================================

class TestCLI(unittest.TestCase):
    def _run_cli(self, *args):
        """Run the defang CLI as a subprocess and return (returncode, stdout, stderr)."""
        cmd = [sys.executable, "-m", "defang"] + list(args)
        src_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        result = subprocess.run(
            cmd, capture_output=True, text=True, cwd=src_dir, env=env,
        )
        return result.returncode, result.stdout, result.stderr

    def test_help_no_args(self):
        rc, stdout, stderr = self._run_cli()
        self.assertEqual(rc, 0)
        self.assertIn("usage:", stderr.lower() + stdout.lower())

    def test_values_stdio(self):
        rc, stdout, stderr = self._run_cli("--values", "google.com,192.168.1.1")
        self.assertEqual(rc, 0)
        self.assertIn("google[.]com", stdout)
        self.assertIn("192[.]168[.]1[.]1", stdout)

    def test_values_ftp(self):
        rc, stdout, stderr = self._run_cli("--values", "ftp://files.domain.com/config.json")
        self.assertEqual(rc, 0)
        self.assertIn("fxp[://]files[.]domain[.]com/config[.]json", stdout)

    def test_verbose_flag(self):
        rc, stdout, stderr = self._run_cli("--values", "google.com", "--verbose")
        self.assertEqual(rc, 0)
        self.assertIn("Processing", stderr)

    def test_light_flag(self):
        rc, stdout, stderr = self._run_cli("--values", "google.com", "--light")
        self.assertEqual(rc, 0)
        self.assertIn("Processing", stderr)

    def test_version(self):
        rc, stdout, stderr = self._run_cli("--version")
        self.assertEqual(rc, 0)

    def test_invalid_input_skipped(self):
        """Invalid values should be skipped, valid ones processed."""
        rc, stdout, stderr = self._run_cli("--values", "google.com,not_valid_at_all", "--verbose")
        self.assertEqual(rc, 0)
        self.assertIn("google[.]com", stdout)
        self.assertIn("Skipped", stderr)

    def test_txt_output(self):
        """Text file output must contain only defanged values."""
        with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as f:
            path = f.name
        try:
            rc, stdout, stderr = self._run_cli(
                "--values", "google.com,10.0.0.1",
                "--output-mode", "txt",
                "--output-file", path,
            )
            self.assertEqual(rc, 0)
            with open(path, encoding="utf-8") as fh:
                content = fh.read()
            lines = content.strip().split("\n")
            self.assertEqual(lines[0], "google[.]com")
            self.assertEqual(lines[1], "10[.]0[.]0[.]1")
            self.assertEqual(len(lines), 2)
        finally:
            os.unlink(path)

    def test_md_output(self):
        """Markdown output must have header and type sections."""
        with tempfile.NamedTemporaryFile(suffix=".md", delete=False) as f:
            path = f.name
        try:
            rc, stdout, stderr = self._run_cli(
                "--values", "google.com,10.0.0.1,::1",
                "--output-mode", "md",
                "--output-file", path,
            )
            self.assertEqual(rc, 0)
            with open(path, encoding="utf-8") as fh:
                content = fh.read()
            self.assertIn("# IOC OBFUSCATION", content)
            self.assertIn("## IP ADDRESSES (v4)", content)
            self.assertIn("## IP ADDRESSES (v6)", content)
            self.assertIn("## Domains", content)
        finally:
            os.unlink(path)

    def test_default_md_output(self):
        """Markdown output without --output-file saves to default dir."""
        rc, stdout, stderr = self._run_cli(
            "--values", "google.com",
            "--output-mode", "md",
        )
        self.assertEqual(rc, 0)
        self.assertIn("Output saved to:", stderr)
        self.assertIn("output", stderr)
        # Clean up auto-generated file
        for line in stderr.splitlines():
            if "Output saved to:" in line:
                path = line.split("Output saved to:")[1].strip()
                if os.path.exists(path):
                    os.unlink(path)

    def test_default_txt_output(self):
        """Text output without --output-file saves to default dir."""
        rc, stdout, stderr = self._run_cli(
            "--values", "google.com",
            "--output-mode", "txt",
        )
        self.assertEqual(rc, 0)
        self.assertIn("Output saved to:", stderr)
        self.assertIn("output", stderr)
        # Clean up
        for line in stderr.splitlines():
            if "Output saved to:" in line:
                path = line.split("Output saved to:")[1].strip()
                if os.path.exists(path):
                    os.unlink(path)


if __name__ == "__main__":
    unittest.main()
