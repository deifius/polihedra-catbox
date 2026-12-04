"""Offline public archive and contributor-priority planning prototype.

No live PoliC coordinator, authentication, or public publishing is implemented.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

TOPICS = {'balanced', 'normative', 'behavior', 'affinity'}
MODES = {'preferred', 'exclusive', 'commons'}


def validate_preference(item):
    if not isinstance(item.get('company_id'), str) or not item['company_id'].strip():
        raise ValueError('company_id required')
    if item.get('topic') not in TOPICS:
        raise ValueError('invalid topic')
    if item.get('mode') not in MODES:
        raise ValueError('invalid mode')
    if not isinstance(item.get('include_refresh'), bool):
        raise ValueError('include_refresh must be boolean')
    return item


def schedule(companies, preferences, slots=10):
    """Deterministic illustrative scheduler, with coverage and refresh capacity.

    Real scheduler must enforce consent, quotas, per-user fairness and rate limits.
    """
    if slots < 0:
        raise ValueError('slots must be nonnegative')
    known = {c['company_id']: c for c in companies}
    for p in preferences:
        validate_preference(p)
    interest = {k: 0 for k in known}
    for p in preferences:
        if p['company_id'] in known:
            interest[p['company_id']] += 1
    new = sorted((c for c in companies if c.get('status') == 'uncharacterized'), key=lambda c: c['company_id'])
    refresh = sorted((c for c in companies if c.get('status') in {'published', 'partial'}), key=lambda c: c['company_id'])
    popular = sorted(companies, key=lambda c: (-interest[c['company_id']], c['company_id']))
    quotas = [('requested', slots * 5 // 10), ('first_pass', slots * 3 // 10), ('refresh', slots - slots * 5 // 10 - slots * 3 // 10)]
    pools = {'requested': popular, 'first_pass': new, 'refresh': refresh}
    result = []
    selected = set()
    for lane, count in quotas:
        for c in pools[lane]:
            if count == 0:
                break
            if c['company_id'] in selected:
                continue
            result.append({'company_id': c['company_id'], 'lane': lane, 'requests': interest[c['company_id']]})
            selected.add(c['company_id'])
            count -= 1
    for c in popular:
        if len(result) >= slots:
            break
        if c['company_id'] not in selected:
            result.append({'company_id': c['company_id'], 'lane': 'spillover', 'requests': interest[c['company_id']]})
            selected.add(c['company_id'])
    return result


def build_archive(profiles):
    """Index published, evidence-linked profiles. Unknown scores remain null."""
    entries = []
    for p in profiles:
        if p.get('publication_status') != 'published':
            continue
        if not p.get('sources') or not p.get('synopsis'):
            raise ValueError('published profiles require synopsis and sources')
        entries.append({k: p.get(k) for k in ('company_id', 'name', 'jurisdiction', 'ticker', 'as_of', 'coverage', 'synopsis', 'sources', 'geometry_status', 'hypocrisy', 'corruption', 'capture')})
    return {'schema_version': '0.2', 'generated_at': datetime.now(timezone.utc).isoformat(), 'profiles': sorted(entries, key=lambda x: x['name'].lower())}


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('command', choices=['schedule', 'archive'])
    ap.add_argument('--input', required=True)
    ap.add_argument('--output', required=True)
    ap.add_argument('--slots', type=int, default=10)
    args = ap.parse_args()
    data = json.loads(Path(args.input).read_text())
    out = schedule(data['companies'], data['preferences'], args.slots) if args.command == 'schedule' else build_archive(data['profiles'])
    Path(args.output).write_text(json.dumps(out, indent=2, ensure_ascii=False) + '\n')

if __name__ == '__main__':
    main()
