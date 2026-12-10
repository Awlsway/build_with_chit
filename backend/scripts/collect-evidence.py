#!/usr/bin/env python3
"""Collect Phase 9 evidence for UAT.

This script automates collection of:
- Build identity (Git SHA, Python version, packages)
- Test results (pytest output)
- Performance benchmarks
- Security test results
- File structure verification

Usage:
    python backend/scripts/collect-evidence.py

Output:
    Creates evidence report in docs/phase_9_evidence/EVIDENCE_REPORT.md
"""
import subprocess
import sys
import json
from pathlib import Path
from datetime import datetime
import platform


def get_git_info():
    """Collect Git repository information."""
    try:
        sha = subprocess.check_output(
            ['git', 'rev-parse', 'HEAD'],
            text=True
        ).strip()

        branch = subprocess.check_output(
            ['git', 'rev-parse', '--abbrev-ref', 'HEAD'],
            text=True
        ).strip()

        return {
            'sha': sha,
            'short_sha': sha[:7],
            'branch': branch
        }
    except subprocess.CalledProcessError as e:
        return {
            'error': str(e)
        }


def get_python_info():
    """Collect Python and package version information."""
    info = {
        'version': sys.version,
        'version_info': {
            'major': sys.version_info.major,
            'minor': sys.version_info.minor,
            'micro': sys.version_info.micro
        },
        'executable': sys.executable
    }

    # Try to get package versions
    packages = ['cryptography', 'pytest', 'fastapi', 'pydantic']
    info['packages'] = {}

    for package in packages:
        try:
            mod = __import__(package)
            info['packages'][package] = getattr(mod, '__version__', 'unknown')
        except ImportError:
            info['packages'][package] = 'not installed'

    return info


def get_system_info():
    """Collect system information."""
    return {
        'platform': platform.platform(),
        'system': platform.system(),
        'release': platform.release(),
        'version': platform.version(),
        'machine': platform.machine(),
        'processor': platform.processor()
    }


def run_integration_tests():
    """Run integration tests and capture results."""
    print("Running integration tests...")

    test_path = "backend/tests/integration/backup/test_e2e_encryption.py"

    try:
        result = subprocess.run(
            ['pytest', test_path, '-v', '--tb=short'],
            capture_output=True,
            text=True,
            timeout=300
        )

        return {
            'exit_code': result.returncode,
            'stdout': result.stdout,
            'stderr': result.stderr,
            'passed': result.returncode == 0
        }
    except subprocess.TimeoutExpired:
        return {
            'error': 'Tests timed out after 300 seconds'
        }
    except Exception as e:
        return {
            'error': str(e)
        }


def run_security_tests():
    """Run security tests and capture results."""
    print("Running security tests...")

    test_path = "backend/tests/security/backup/"

    try:
        result = subprocess.run(
            ['pytest', test_path, '-v', '--tb=short'],
            capture_output=True,
            text=True,
            timeout=300
        )

        return {
            'exit_code': result.returncode,
            'stdout': result.stdout,
            'stderr': result.stderr,
            'passed': result.returncode == 0
        }
    except subprocess.TimeoutExpired:
        return {
            'error': 'Tests timed out after 300 seconds'
        }
    except Exception as e:
        return {
            'error': str(e)
        }


def run_performance_tests():
    """Run performance tests and capture results."""
    print("Running performance tests...")

    test_path = "backend/tests/performance/backup/test_performance.py"

    try:
        result = subprocess.run(
            ['pytest', test_path, '-v', '--tb=short', '-s'],
            capture_output=True,
            text=True,
            timeout=600
        )

        return {
            'exit_code': result.returncode,
            'stdout': result.stdout,
            'stderr': result.stderr,
            'passed': result.returncode == 0
        }
    except subprocess.TimeoutExpired:
        return {
            'error': 'Tests timed out after 600 seconds'
        }
    except Exception as e:
        return {
            'error': str(e)
        }


def verify_file_structure():
    """Verify Phase 9 file structure."""
    expected_files = [
        'backend/app/services/backup/crypto.py',
        'backend/app/services/backup/archive_format.py',
        'backend/app/services/backup/password_setup.py',
        'backend/app/services/backup/dpapi.py',
        'backend/tests/integration/backup/test_e2e_encryption.py',
        'backend/tests/security/backup/test_dpapi.py',
        'backend/tests/security/backup/test_password_security.py',
        'backend/tests/performance/backup/test_performance.py',
        'docs/phase_9_evidence/UAT_PROCEDURES.md',
        'docs/phase_9_evidence/PERFORMANCE_RESULTS.md',
        'docs/phase_9_evidence/SECURITY_VERIFICATION.md',
        'docs/guides/backup_user_guide.md'
    ]

    results = {}
    for file_path in expected_files:
        path = Path(file_path)
        results[file_path] = {
            'exists': path.exists(),
            'size': path.stat().st_size if path.exists() else 0
        }

    return results


def parse_test_summary(output: str):
    """Parse pytest output for summary statistics."""
    lines = output.split('\n')

    for line in lines:
        if 'passed' in line.lower() or 'failed' in line.lower():
            # Look for pytest summary line
            if '=====' in line or '-----' in line:
                continue
            return line.strip()

    return 'No summary found'


def generate_report(evidence):
    """Generate markdown evidence report."""
    report = []

    report.append("# Phase 9 Evidence Report")
    report.append("")
    report.append(f"**Generated:** {datetime.now().isoformat()}")
    report.append("")

    # Build Identity
    report.append("## Build Identity")
    report.append("")
    git = evidence['git']
    if 'error' not in git:
        report.append(f"- **Git SHA:** {git['sha']}")
        report.append(f"- **Branch:** {git['branch']}")
    else:
        report.append(f"- **Git Error:** {git['error']}")

    report.append("")
    py = evidence['python']
    report.append(f"- **Python:** {py['version_info']['major']}.{py['version_info']['minor']}.{py['version_info']['micro']}")
    report.append(f"- **Executable:** {py['executable']}")
    report.append("")

    report.append("### Package Versions")
    report.append("")
    for pkg, ver in py['packages'].items():
        report.append(f"- {pkg}: {ver}")
    report.append("")

    # System Info
    report.append("## System Information")
    report.append("")
    sys_info = evidence['system']
    report.append(f"- **Platform:** {sys_info['platform']}")
    report.append(f"- **System:** {sys_info['system']}")
    report.append(f"- **Machine:** {sys_info['machine']}")
    report.append("")

    # File Structure
    report.append("## File Structure Verification")
    report.append("")
    files = evidence['files']
    existing = sum(1 for f in files.values() if f['exists'])
    total = len(files)
    report.append(f"**Files Found:** {existing}/{total}")
    report.append("")

    missing = [path for path, info in files.items() if not info['exists']]
    if missing:
        report.append("**Missing Files:**")
        for path in missing:
            report.append(f"- {path}")
        report.append("")

    # Test Results
    report.append("## Test Results")
    report.append("")

    # Integration Tests
    report.append("### Integration Tests")
    report.append("")
    int_tests = evidence['integration_tests']
    if 'error' not in int_tests:
        report.append(f"**Status:** {'✅ PASSED' if int_tests['passed'] else '❌ FAILED'}")
        report.append(f"**Exit Code:** {int_tests['exit_code']}")
        report.append("")
        summary = parse_test_summary(int_tests['stdout'])
        report.append(f"**Summary:** {summary}")
        report.append("")
        report.append("<details>")
        report.append("<summary>Full Output</summary>")
        report.append("")
        report.append("```")
        report.append(int_tests['stdout'])
        report.append("```")
        report.append("</details>")
    else:
        report.append(f"**Error:** {int_tests['error']}")
    report.append("")

    # Security Tests
    report.append("### Security Tests")
    report.append("")
    sec_tests = evidence['security_tests']
    if 'error' not in sec_tests:
        report.append(f"**Status:** {'✅ PASSED' if sec_tests['passed'] else '❌ FAILED'}")
        report.append(f"**Exit Code:** {sec_tests['exit_code']}")
        report.append("")
        summary = parse_test_summary(sec_tests['stdout'])
        report.append(f"**Summary:** {summary}")
        report.append("")
        report.append("<details>")
        report.append("<summary>Full Output</summary>")
        report.append("")
        report.append("```")
        report.append(sec_tests['stdout'])
        report.append("```")
        report.append("</details>")
    else:
        report.append(f"**Error:** {sec_tests['error']}")
    report.append("")

    # Performance Tests
    report.append("### Performance Tests")
    report.append("")
    perf_tests = evidence['performance_tests']
    if 'error' not in perf_tests:
        report.append(f"**Status:** {'✅ PASSED' if perf_tests['passed'] else '❌ FAILED'}")
        report.append(f"**Exit Code:** {perf_tests['exit_code']}")
        report.append("")
        summary = parse_test_summary(perf_tests['stdout'])
        report.append(f"**Summary:** {summary}")
        report.append("")
        report.append("<details>")
        report.append("<summary>Full Output</summary>")
        report.append("")
        report.append("```")
        report.append(perf_tests['stdout'])
        report.append("```")
        report.append("</details>")
    else:
        report.append(f"**Error:** {perf_tests['error']}")
    report.append("")

    # Overall Summary
    report.append("## Overall Summary")
    report.append("")

    all_passed = (
        int_tests.get('passed', False) and
        sec_tests.get('passed', False) and
        perf_tests.get('passed', False)
    )

    if all_passed:
        report.append("✅ **All tests passed**")
    else:
        report.append("❌ **Some tests failed - review results above**")

    report.append("")
    report.append("---")
    report.append("")
    report.append("**Evidence collected by:** `backend/scripts/collect-evidence.py`")

    return '\n'.join(report)


def main():
    """Main evidence collection routine."""
    print("=" * 60)
    print("Phase 9 Evidence Collection")
    print("=" * 60)
    print()

    evidence = {}

    # Collect build identity
    print("Collecting build identity...")
    evidence['git'] = get_git_info()
    evidence['python'] = get_python_info()
    evidence['system'] = get_system_info()

    # Verify file structure
    print("Verifying file structure...")
    evidence['files'] = verify_file_structure()

    # Run tests
    evidence['integration_tests'] = run_integration_tests()
    evidence['security_tests'] = run_security_tests()
    evidence['performance_tests'] = run_performance_tests()

    # Generate report
    print()
    print("Generating evidence report...")
    report = generate_report(evidence)

    # Write report
    output_path = Path('docs/phase_9_evidence/EVIDENCE_REPORT.md')
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(report, encoding='utf-8')

    print(f"Evidence report written to: {output_path}")
    print()

    # Also save raw JSON
    json_path = Path('docs/phase_9_evidence/evidence_data.json')
    json_path.write_text(json.dumps(evidence, indent=2), encoding='utf-8')
    print(f"Raw evidence data written to: {json_path}")

    print()
    print("=" * 60)
    print("Evidence collection complete")
    print("=" * 60)

    return 0


if __name__ == '__main__':
    sys.exit(main())
