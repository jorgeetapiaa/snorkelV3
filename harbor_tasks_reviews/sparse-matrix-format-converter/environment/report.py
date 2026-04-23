"""Report generation utilities."""
import json


def write_report(report_data, output_path):
    """Write analysis report as JSON."""
    with open(output_path, 'w') as f:
        json.dump(report_data, f, indent=2)
