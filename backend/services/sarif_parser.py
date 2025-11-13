"""
SARIF parser service implementing ADR-005 (Parse SARIF to findings).
"""
from typing import List, Dict


class SarifParser:
    """
    Parse SARIF 2.1.0 format and extract findings.
    Based on ADR-005: Parse SARIF to normalized findings.
    """

    SEVERITY_MAP = {
        'error': 'high',
        'warning': 'medium',
        'note': 'low',
        'none': 'info',
    }

    def parse_sarif(self, sarif_data: dict) -> dict:
        """
        Parse SARIF and extract summary + findings.

        Returns:
            {
                'summary': {...},  # For scans.sarif_summary
                'findings': [...]  # For findings table
            }
        """
        run = sarif_data['runs'][0]  # Most tools output single run

        # Extract summary metadata
        summary = self._extract_summary(run)

        # Extract findings
        findings = []
        for idx, result in enumerate(run.get('results', [])):
            finding = self._parse_result(result, idx)
            findings.append(finding)

        return {
            'summary': summary,
            'findings': findings,
        }

    def _extract_summary(self, run: dict) -> dict:
        """Extract summary metadata from SARIF run."""
        tool = run['tool']['driver']

        return {
            'tool': {
                'name': tool.get('name'),
                'version': tool.get('version'),
                'uri': tool.get('informationUri'),
            },
            'invocations': run.get('invocations', []),
            'rules': [
                {
                    'id': rule['id'],
                    'name': rule.get('shortDescription', {}).get('text'),
                    'level': rule.get('defaultConfiguration', {}).get('level', 'warning'),
                }
                for rule in tool.get('rules', [])
            ],
            'results_count': len(run.get('results', [])),
        }

    def _parse_result(self, result: dict, index: int) -> dict:
        """Parse a single SARIF result into finding dict."""
        # Extract location
        location = result['locations'][0]['physicalLocation']
        artifact = location['artifactLocation']
        region = location.get('region', {})

        # Extract severity
        level = result.get('level', 'warning')
        severity = self.SEVERITY_MAP.get(level, 'medium')

        # Extract metadata (fixes, code flows, etc.)
        metadata = {
            'kind': result.get('kind', 'fail'),
            'fixes': result.get('fixes', []),
            'code_flows': result.get('codeFlows', []),
            'related_locations': result.get('relatedLocations', []),
            'tags': [],
        }

        # Extract CWE tags if present
        if 'properties' in result and 'tags' in result['properties']:
            metadata['tags'] = result['properties']['tags']

        return {
            'file_path': artifact.get('uri', artifact.get('uriBaseId', '')),
            'line_number': region.get('startLine'),
            'line_end_number': region.get('endLine'),
            'column_number': region.get('startColumn'),
            'column_end_number': region.get('endColumn'),
            'rule_id': result.get('ruleId', 'unknown'),
            'severity': severity,
            'message': result.get('message', {}).get('text', ''),
            'metadata': metadata,
            'sarif_result_index': index,
        }
