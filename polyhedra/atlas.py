"""Evidence-honest city payload for the Gibson interface.

Only stored, source-linked public propositions (some preliminary) and *lexical* artifacts are
sent to the browser. A source-only record must never acquire implied observed
behavior or moral scores because of its visualization.
"""
import json
from pathlib import Path
from .commons import ROOT, archive, company_detail, queue
from .shared import page_companies, revision
from .geometry import get_geometry, input_rows, geometry_status
from .coverage import coverage, document_terms
from .observed import observation_stats, public_observations, get_report_geometry, public_context_links

BUNDLED_LEXICAL = ROOT / 'artifacts' / 'vaisala-lexical-v0.2.json'


def _load_lexical(company_id, version_paths):
    candidates = []
    for item in version_paths:
        raw = item.get('artifact_path')
        if raw:
            candidate = Path(raw)
            if not candidate.is_absolute():
                candidate = ROOT / candidate
            # Prevent publication metadata becoming arbitrary server file read.
            try:
                candidate.resolve().relative_to((ROOT / 'artifacts').resolve())
            except ValueError:
                continue
            candidates.append(candidate)
    if company_id == 'vaisala':
        candidates.append(BUNDLED_LEXICAL)
    for path in candidates:
        try:
            if path.stat().st_size > 2_000_000:
                continue
            artifact = json.loads(path.read_text(encoding='utf-8'))
            if artifact.get('company_id') != company_id:
                continue
            if artifact.get('method') != 'tfidf_bigram_svd_3d_lexical_baseline':
                continue
            pts = artifact.get('points', [])
            if not isinstance(pts, list) or len(pts) > 3000:
                continue
            normalized = []
            for point in pts:
                xyz = point.get('coords')
                if not isinstance(xyz, list) or len(xyz) != 3:
                    continue
                if not all(isinstance(v, (int, float)) and abs(v) < 1e6 for v in xyz):
                    continue
                normalized.append({'id': str(point['id']), 'domain': str(point['domain']), 'coords': xyz})
            if normalized:
                return {
                    'kind': 'lexical_point_cloud',
                    'method': artifact['method'],
                    'status': '3D lexical SVD; NOT a validated behavioral or ethical polyhedron',
                    'points': normalized,
                    'edges': [{'source': n['proposition_id'], 'target': edge['proposition_id']}
                              for n in artifact.get('nearest_neighbors', [])
                              for edge in n.get('neighbors', [])[:2]],
                    'explained_variance_ratio': artifact.get('explained_variance_ratio', []),
                    'artifact_origin': 'bundled_baseline' if path.resolve() == BUNDLED_LEXICAL.resolve() else 'versioned_artifact',
                }
        except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError):
            continue
    return None


def _facades_for_propositions(propositions, provisional_previews=(), report_previews=()):
    """Short, source-derived façade text. Never turn declarations into actions or scores."""
    principles = [str(p['text'])[:190] for p in propositions
                  if p.get('modality') in ('value', 'obligation', 'prohibition')]
    intentions = [str(p['text'])[:190] for p in propositions
                  if p.get('modality') in ('aspiration', 'target', 'strategy', 'commitment')]
    provisional = ['PROVISIONAL / NOT REVIEWED'] + [str(p['text'])[:155] for p in provisional_previews[:4]] if provisional_previews else []
    reporting=['PROVISIONAL MEDIA REPORTS / NOT VERIFIED ACTIONS']
    for report in report_previews:
        if report['exact_passage']:
            reporting.append('REPORTED: '+report['exact_passage'][:175])
        else:
            reporting.append('UNVERIFIED NEWS LEAD: '+report['title'][:165])
        if len(reporting)>=6:break
    return [
        principles[:6] or provisional or ['NO CLASSIFIED PRINCIPLE STATEMENTS'],
        intentions[:6] or ['NO CLASSIFIED PUBLIC INTENTIONS'],
        reporting if report_previews else ['NO INDEPENDENT ACTIONS INGESTED', 'OBSERVED BEHAVIOR UNKNOWN'],
        ['UNASSESSED: CONTRADICTION / OMISSION',
         'UNASSESSED: DISPLACEMENT',
         'UNASSESSED: CORRUPTION / CAPTURE'],
    ]


def atlas_snapshot(db, limit=75, offset=0, search=''):
    """Return organizations, evidence-backed declared projections and queue.

    Never fabricate observed geometry, scores, geolocations or relationships.
    """
    page,total = page_companies(db, limit, offset, search)
    archive_by_id = {a['id']: a for a in archive(db)}
    queue_rows = queue(db)
    priority_by_id = {q['id']: q for q in queue_rows}
    organizations = []
    for record in page:
        detail = company_detail(db, record['id'])
        propositions = detail['propositions']
        version = archive_by_id.get(record['id'])
        provisional_rows=input_rows(db,record['id'],'provisional')
        previews=[r for r in provisional_rows if r['confidence']=='unreviewed_source_excerpt'][:6]
        report_stats=observation_stats(db,record['id'])
        report_previews=public_observations(db,record['id'],limit=6)
        observed_projection=get_report_geometry(db,record['id'])
        reviewed_count=db.execute('SELECT COUNT(DISTINCT p.proposition_id) FROM propositions p JOIN version_propositions vp ON vp.company_id=p.company_id AND vp.proposition_id=p.proposition_id JOIN versions v ON v.company_id=vp.company_id AND v.version=vp.version AND v.reviewed=1 WHERE p.company_id=?',(record['id'],)).fetchone()[0]
        projection = get_geometry(db,record['id'],'reviewed')
        if projection:
            projection={**projection,'kind':'lexical_point_cloud','status':'Operator-reviewed lexical geometry; not a behavioral assessment'}
        provisional_projection=get_geometry(db,record['id'],'provisional')
        if not provisional_projection and propositions and not projection:
            # The bundled Vaisala artifact is a preliminary/unreviewed baseline;
            # it must not masquerade as operator-reviewed geometry.
            provisional_projection=_load_lexical(record['id'], detail['versions'])
        if provisional_projection:
            provisional_projection={**provisional_projection,'kind':'lexical_point_cloud',
                'status':'PROVISIONAL lexical geometry; source inputs are not independently verified'}
        organizations.append({
            **record,
            'declaration_count': len(propositions),
            'reviewed_declaration_count': reviewed_count,
            'provisional_count': len(provisional_rows),
            'provisional_previews': [{'id':r['id'],'text':r['text'][:350],
                                      'source_url':r['source_url'],'confidence':r['confidence']}
                                     for r in previews],
            'observation_count': 0,  # Media reports are not established action facts.
            'reported_lead_count':report_stats['lead_count'],
            'reported_action_count':report_stats['report_count'],
            'report_attribution_reviewed_count':report_stats['attribution_reviewed_count'],
            'reported_previews':report_previews,
            'context_links':public_context_links(db,record['id']),
            'observed_projection':observed_projection,
            'domains': detail['domains'],
            'research_coverage': coverage(db,record['id']),
            'semantic_terms': document_terms(input_rows(db,record['id'],'reviewed') + provisional_rows),
            'latest_version': version['version'] if version else None,
            'reviewed': bool(version['reviewed']) if version else False,
            'publication_status': ('operator_reviewed_published' if version['reviewed'] else 'preliminary_unreviewed') if version else 'not_published',
            'synopsis': version['synopsis'] if version else 'Nominated; awaiting identity verification and public sources.',
            'projection': projection,
            'provisional_projection': provisional_projection,
            'geometry_status': geometry_status(db,record['id']),
            'facades': _facades_for_propositions(propositions, previews, report_previews),
            'assessments': {'hypocrisy': None, 'corruption': None, 'capture': None,
                            'contradiction': None, 'omission': None, 'displacement': None},
            'relationships': [],  # No verified inter-company relationships yet.
            'headquarters': None,  # Jurisdiction is not a geolocation.
            'queue_points': priority_by_id[record['id']]['priority_points'],
            'compute_eligible': priority_by_id[record['id']]['compute_eligible'],
        })
    return {
        'schema_version': '0.8.0',
        'revision':revision(db), 'total':total, 'offset':offset, 'limit':limit,
        'next_offset':offset+len(page) if offset+len(page)<total else None,
        'instance_scope':'shared_single_server',
        'dataset_kind': 'source_backed',
        'research_status': 'Declarations plus provisional third-party reporting. No verified behavioral, capture or corruption assessments.',
        'layouts': ['semantic', 'geographic', 'relational'],
        'semantic_comparability': False,  # Not enough cross-company vectors.
        'organizations': organizations,
        'queue': queue_rows if offset==0 else [],
    }
