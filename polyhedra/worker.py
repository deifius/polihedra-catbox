"""Opt-in local Catnap worker: computes an actual lexical baseline, not neural embeddings."""
import argparse
import os
import hashlib
import json
from collections import Counter
from pathlib import Path
from .commons import ROOT, connect, initialize, publish, queue

FOCUS_DOMAINS = {
    'all': (), 'climate': ('Environment','Purpose','Society'),
    'people': ('People',), 'governance': ('Integrity','Governance'),
    'customer': ('Customer',), 'innovation': ('Innovation',),
    'finance': ('Growth',), 'quality': ('Quality',),
}



def compute(db, company_id, output_dir):
    props = db.execute('SELECT proposition_id,domain,text,source_url FROM propositions WHERE company_id=? ORDER BY proposition_id',
                       (company_id,)).fetchall()
    if len(props) < 3:
        raise ValueError('Company requires at least 3 sourced propositions for computation.')
    try:
        from sklearn.decomposition import TruncatedSVD
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity
    except ImportError as exc:
        raise RuntimeError('Install scikit-learn to run the baseline worker.') from exc
    focus_votes = db.execute('SELECT focus,SUM(priority) AS points FROM preferences WHERE company_id=? GROUP BY focus ORDER BY points DESC,focus ASC', (company_id,)).fetchall()
    focus = focus_votes[0]['focus'] if focus_votes else 'all'
    focus_domains = FOCUS_DOMAINS[focus]
    priority_ids = [p['proposition_id'] for p in props if not focus_domains or p['domain'] in focus_domains]
    texts = [r['text'] for r in props]
    X = TfidfVectorizer(ngram_range=(1,2), stop_words='english').fit_transform(texts)
    similarities = cosine_similarity(X)
    neighbors = []
    for i, p in enumerate(props):
        nearest = sorted((j for j in range(len(props)) if j != i), key=lambda j: (-similarities[i,j], j))[:3]
        neighbors.append({'proposition_id':p['proposition_id'], 'neighbors':[
            {'proposition_id':props[j]['proposition_id'],'cosine':round(float(similarities[i,j]),6)} for j in nearest]})
    n_components = min(3, X.shape[0]-1, X.shape[1]-1)
    if n_components < 2:
        raise ValueError('Not enough independent features to project.')
    svd = TruncatedSVD(n_components=n_components, random_state=0)
    coords = svd.fit_transform(X)
    projected = [[round(float(v),6) for v in row] + [0.0]*(3-n_components) for row in coords]
    payload = {
        'company_id':company_id, 'method':'tfidf_bigram_svd_3d_lexical_baseline',
        'embedding_model':'none', 'geometry_status':'3d_projection_only_not_full_polyhedron',
        'n_propositions':len(props), 'domain_counts':dict(Counter(r['domain'] for r in props)),
        'community_priority_focus':focus, 'priority_proposition_ids':priority_ids,
        'explained_variance_ratio':[round(float(x),6) for x in svd.explained_variance_ratio_],
        'points':[{'id':p['proposition_id'], 'domain':p['domain'], 'coords':projected[i], 'source_url':p['source_url']} for i,p in enumerate(props)],
        'nearest_neighbors':neighbors, 'hypocrisy':None, 'corruption':None, 'capture':None,
        'caveat':'Lexical projection of analyst paraphrases; not a validated moral, legal or behavioral assessment.'
    }
    outdir = Path(output_dir)
    outdir.mkdir(parents=True, exist_ok=True)
    out = outdir / f'{company_id}-lexical-v0.2.json'
    encoded = (json.dumps(payload, indent=2, sort_keys=True)+'\n').encode()
    out.write_bytes(encoded)
    source_hash = hashlib.sha256(json.dumps([dict(p) for p in props], sort_keys=True).encode()).hexdigest()
    synopsis = (f'{len(props)} declared propositions analyzed with TF-IDF nearest neighbors and a 3D SVD projection. Community focus: {focus}. '
                'This is a lexical declaration-only baseline; no behavioral findings or H/C/K scores. '
                'Independent review has not yet occurred.')
    publish(db, company_id, '0.2-lexical-baseline', synopsis, source_hash,
            str(out.relative_to(ROOT)) if out.is_relative_to(ROOT) else str(out))
    return out


def main():
    ap = argparse.ArgumentParser(description='Run local, consenting Catnap compute for an eligible company')
    ap.add_argument('--db', default=str(ROOT/'data'/'commons.sqlite3'))
    ap.add_argument('--company', help='company ID; default highest-priority eligible company')
    ap.add_argument('--consent', action='store_true', help='explicitly authorize local computation')
    ap.add_argument('--output-dir', default=str(ROOT/'artifacts'))
    ap.add_argument('--nice', type=int, default=19, choices=range(0,20), metavar='0..19',
                    help='Lower OS scheduling priority on platforms supporting os.nice (default 19)')
    args = ap.parse_args()
    if not args.consent:
        ap.error('Catnap requires explicit --consent')
    if args.nice and hasattr(os, 'nice'):
        try:
            os.nice(args.nice)
            print(f'Lowered local worker scheduling priority by nice +{args.nice}.')
        except OSError as exc:
            print(f'Notice: operating system did not permit changing niceness: {exc}')
    elif args.nice:
        print('Notice: this operating system does not support os.nice; enforce priorities externally.')
    db = initialize(args.db)
    candidates = [r for r in queue(db) if r['compute_eligible']]
    company_id = args.company or (candidates[0]['id'] if candidates else None)
    if not company_id or company_id not in {r['id'] for r in candidates}:
        ap.error('No eligible company with collected source propositions')
    out = compute(db, company_id, args.output_dir)
    print(f'Computed: {out}')

if __name__ == '__main__':
    main()
