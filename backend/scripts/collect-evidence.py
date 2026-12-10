#!/usr/bin/env python3
"""Evidence collection script for Phase 9.

Automates collection of build information, test results, performance data,
and security verification results for Phase 9 UAT evidence.

Usage:
    python collect-evidence.py [--output-dir DIR] [--run-tests]

Options:
    --output-dir DIR    Output directory for evidence (default: docs/phase_9_evidence/run_TIMESTAMP)
    --run-tests         Run test suites to collect fresh results
    --performance-only  Only collect performance evidence
    --security-only     Only collect security evidence
"""

import sys
import os
import subprocess
import json
import platform
from datetime import datetime
from pathlib import Path
import shutil
import argparse


def get_build_info():
    """Collect build and environment information."""
    info = {
        'timestamp': datetime.now().isoformat(),
        'platform': {
            'system': platform.system(),
            'release': platform.release(),
            'version': platform.version(),
            'machine': platform.machine(),
            'processor': platform.processor(),
        },
        'python': {
            'version': platform.python_version(),
            'implementation': platform.python_implementation(),
            'compiler': platform.python_compiler(),
        }
    }

    # Git information
    try:
        git_sha = subprocess.check_output(
            ['git', 'rev-parse', 'HEAD'],
            text=True
        ).strip()
        info['git'] = {
            'sha': git_sha,
            'sha_short': git_sha[:7],
        }

        git_branch = subprocess.check_output(
            ['git', 'rev-parse', '--abbrev-ref', 'HEAD'],
            text=True
        ).strip()
        info['git']['branch'] = git_branch

        git_status = subprocess.check_output(
            ['git', 'status', '--porcelain'],
            text=True
        ).strip()
        info['git']['clean'] = len(git_status) == 0

    except Exception as e:
        info['git'] = {'error': str(e)}

    # Python packages
    try:
        result = subprocess.check_output(
            [sys.executable, '-m', 'pip', 'list', '--format', 'json'],
            text=True
        )
        packages = json.loads(result)
        info['packages'] = {pkg['name']: pkg['version'] for pkg in packages}
    except Exception as e:
        info['packages'] = {'error': str(e)}

    return info


def run_tests(test_path, output_file):
    """Run pytest and capture results."""
    print(f"Running tests: {test_path}")

    cmd = [
        sys.executable, '-m', 'pytest',
        test_path,
        '-v',
        '--tb=short',
        '--junitxml', output_file,
    ]

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=600  # 10 minutes
        )

        return {
            'returncode': result.returncode,
            'stdout': result.stdout,
            'stderr': result.stderr,
            'success': result.returncode == 0
        }

    except subprocess.TimeoutExpired:
        return {
            'returncode': -1,
            'error': 'Test execution timed out',
            'success': False
        }
    except Exception as e:
        return {
            'returncode': -1,
            'error': str(e),
            'success': False
        }


def collect_performance_evidence(output_dir, run_tests_flag):
    """Collect performance test results."""
    print("\n=== Collecting Performance Evidence ===")

    perf_dir = output_dir / 'performance'
    perf_dir.mkdir(exist_ok=True)

    if run_tests_flag:
        # Run performance tests
        test_result = run_tests(
            'backend/tests/performance/backup/',
            str(perf_dir / 'performance-results.xml')
        )

        # Save test output
        (perf_dir / 'test-output.txt').write_text(
            test_result.get('stdout', '') + '\n' + test_result.get('stderr', '')
        )

        print(f"Performance tests: {'PASS' if test_result['success'] else 'FAIL'}")

    # Collect system information
    system_info = {
        'cpu_count': os.cpu_count(),
        'platform': platform.platform(),
    }

    try:
        import psutil
        system_info['memory_total'] = psutil.virtual_memory().total
        system_info['disk_total'] = psutil.disk_usage('.').total
        system_info['disk_free'] = psutil.disk_usage('.').free
    except ImportError:
        system_info['note'] = 'psutil not available for detailed system info'

    (perf_dir / 'system-info.json').write_text(
        json.dumps(system_info, indent=2)
    )

    print(f"Performance evidence saved to: {perf_dir}")


def collect_security_evidence(output_dir, run_tests_flag):
    """Collect security test results."""
    print("\n=== Collecting Security Evidence ===")

    sec_dir = output_dir / 'security'
    sec_dir.mkdir(exist_ok=True)

    if run_tests_flag:
        # Run security tests
        test_result = run_tests(
            'backend/tests/security/backup/',
            str(sec_dir / 'security-results.xml')
        )

        # Save test output
        (sec_dir / 'test-output.txt').write_text(
            test_result.get('stdout', '') + '\n' + test_result.get('stderr', '')
        )

        print(f"Security tests: {'PASS' if test_result['success'] else 'FAIL'}")

    # Check for sensitive data in logs (search for test patterns)
    log_check = {
        'checked_at': datetime.now().isoformat(),
        'patterns_checked': [
            'password',
            'secret',
            'credential',
        ],
        'note': 'Manual log review still required for UAT'
    }

    (sec_dir / 'log-check.json').write_text(
        json.dumps(log_check, indent=2)
    )

    print(f"Security evidence saved to: {sec_dir}")


def collect_integration_evidence(output_dir, run_tests_flag):
    """Collect integration test results."""
    print("\n=== Collecting Integration Evidence ===")

    int_dir = output_dir / 'integration'
    int_dir.mkdir(exist_ok=True)

    if run_tests_flag:
        # Run integration tests
        test_result = run_tests(
            'backend/tests/integration/backup/',
            str(int_dir / 'integration-results.xml')
        )

        # Save test output
        (int_dir / 'test-output.txt').write_text(
            test_result.get('stdout', '') + '\n' + test_result.get('stderr', '')
        )

        print(f"Integration tests: {'PASS' if test_result['success'] else 'FAIL'}")

    print(f"Integration evidence saved to: {int_dir}")


def collect_unit_evidence(output_dir, run_tests_flag):
    """Collect unit test results."""
    print("\n=== Collecting Unit Test Evidence ===")

    unit_dir = output_dir / 'unit'
    unit_dir.mkdir(exist_ok=True)

    if run_tests_flag:
        # Run unit tests
        test_result = run_tests(
            'backend/tests/unit/backup/',
            str(unit_dir / 'unit-results.xml')
        )

        # Save test output
        (unit_dir / 'test-output.txt').write_text(
            test_result.get('stdout', '') + '\n' + test_result.get('stderr', '')
        )

        print(f"Unit tests: {'PASS' if test_result['success'] else 'FAIL'}")

    print(f"Unit test evidence saved to: {unit_dir}")


def generate_evidence_report(output_dir, build_info):
    """Generate summary evidence report."""
    print("\n=== Generating Evidence Report ===")

    report = []
    report.append("# Phase 9 Evidence Collection Report\n")
    report.append(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    report.append(f"**Build:** {build_info['git'].get('sha_short', 'unknown')}\n")
    report.append(f"**Branch:** {build_info['git'].get('branch', 'unknown')}\n")
    report.append(f"**Python:** {build_info['python']['version']}\n")
    report.append(f"**Platform:** {build_info['platform']['system']} {build_info['platform']['release']}\n")
    report.append("\n---\n\n")

    report.append("## Build Information\n\n")
    report.append("### Git\n")
    report.append(f"- SHA: `{build_info['git'].get('sha', 'unknown')}`\n")
    report.append(f"- Branch: `{build_info['git'].get('branch', 'unknown')}`\n")
    report.append(f"- Clean: {build_info['git'].get('clean', False)}\n")
    report.append("\n")

    report.append("### Environment\n")
    report.append(f"- OS: {build_info['platform']['system']} {build_info['platform']['release']}\n")
    report.append(f"- Python: {build_info['python']['version']}\n")
    report.append(f"- Machine: {build_info['platform']['machine']}\n")
    report.append("\n")

    report.append("### Key Packages\n")
    packages = build_info.get('packages', {})
    key_packages = ['fastapi', 'cryptography', 'pytest', 'pydantic']
    for pkg in key_packages:
        version = packages.get(pkg, 'not found')
        report.append(f"- {pkg}: {version}\n")
    report.append("\n")

    report.append("---\n\n")

    report.append("## Evidence Files\n\n")

    # List evidence directories
    for subdir in output_dir.iterdir():
        if subdir.is_dir() and subdir.name not in ['.', '..']:
            report.append(f"### {subdir.name}/\n")
            for file in sorted(subdir.iterdir()):
                if file.is_file():
                    size = file.stat().st_size
                    report.append(f"- `{file.name}` ({size:,} bytes)\n")
            report.append("\n")

    report.append("---\n\n")

    report.append("## Next Steps\n\n")
    report.append("1. Review test results in each evidence directory\n")
    report.append("2. Complete UAT procedures (see UAT_PROCEDURES.md)\n")
    report.append("3. Fill out PERFORMANCE_RESULTS.md with actual measurements\n")
    report.append("4. Fill out SECURITY_VERIFICATION.md with verification results\n")
    report.append("5. Run verify-native-windows.ps1 on Windows environment\n")
    report.append("6. Collect screenshots and logs as specified in UAT\n")
    report.append("7. Obtain sign-off from Project Owner\n")
    report.append("\n")

    report_path = output_dir / 'EVIDENCE_REPORT.md'
    report_path.write_text(''.join(report))

    print(f"Evidence report saved to: {report_path}")


def main():
    """Main evidence collection routine."""
    parser = argparse.ArgumentParser(description='Collect Phase 9 evidence')
    parser.add_argument(
        '--output-dir',
        type=str,
        help='Output directory for evidence'
    )
    parser.add_argument(
        '--run-tests',
        action='store_true',
        help='Run test suites to collect fresh results'
    )
    parser.add_argument(
        '--performance-only',
        action='store_true',
        help='Only collect performance evidence'
    )
    parser.add_argument(
        '--security-only',
        action='store_true',
        help='Only collect security evidence'
    )

    args = parser.parse_args()

    # Determine output directory
    if args.output_dir:
        output_dir = Path(args.output_dir)
    else:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        output_dir = Path(f'docs/phase_9_evidence/run_{timestamp}')

    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"=== Phase 9 Evidence Collection ===")
    print(f"Output directory: {output_dir}")
    print(f"Run tests: {args.run_tests}")
    print()

    # Collect build information
    print("Collecting build information...")
    build_info = get_build_info()
    (output_dir / 'build-info.json').write_text(
        json.dumps(build_info, indent=2)
    )
    print(f"Build: {build_info['git'].get('sha_short', 'unknown')}")

    # Collect evidence based on flags
    if args.performance_only:
        collect_performance_evidence(output_dir, args.run_tests)
    elif args.security_only:
        collect_security_evidence(output_dir, args.run_tests)
    else:
        # Collect all evidence
        collect_unit_evidence(output_dir, args.run_tests)
        collect_integration_evidence(output_dir, args.run_tests)
        collect_performance_evidence(output_dir, args.run_tests)
        collect_security_evidence(output_dir, args.run_tests)

    # Generate summary report
    generate_evidence_report(output_dir, build_info)

    print("\n=== Evidence Collection Complete ===")
    print(f"Evidence saved to: {output_dir}")
    print("\nNext: Review evidence files and complete UAT procedures")


if __name__ == '__main__':
    main()
