"""Offline deterministic demonstration of proposition aggregation; no moral scoring."""
import argparse
import json
from collections import Counter
from pathlib import Path

ALLOWED = {'aspiration', 'objective', 'obligation', 'prohibition'}

def profile(data):
    if not data.get('company_id'):
        raise ValueError('company_id is required')
    propositions = data.get('propositions', [])
    for p in propositions:
        if p.get('modality') not in ALLOWED:
            raise ValueError('Invalid modality')
        if not p.get('source_url') or not p.get('text'):
            raise ValueError('Each proposition needs text and source_url')
    counts = Counter(p['modality'] for p in propositions)
    return {'company_id': data['company_id'], 'normative_proposition_count': len(propositions),
            'modalities': dict(sorted(counts.items())), 'geometry_status': 'not_computed',
            'hypocrisy': None, 'corruption': None, 'capture': None,
            'evidence_status': 'declarations_only', 'schema_version': '0.1'}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    data = json.loads(Path(args.input).read_text())
    Path(args.output).write_text(json.dumps(profile(data), indent=2) + '\n')

if __name__ == '__main__':
    main()
