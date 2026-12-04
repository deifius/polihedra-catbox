"""Research breadth diagnostics, not a scientific score or a quota for assertions.

The legacy Vaisala pilot uses 50 *analyst paraphrases* from seven URLs.
This module compares counts without mislabelling preliminary data as verified.
"""
from collections import Counter
import re
from urllib.parse import urlsplit

BASELINE = {'source_urls': 7, 'propositions': 50, 'domains': 10,
            'provenance': 'Vaisala analyst-paraphrased pilot; exact-passage verification recommended'}
STOPWORDS = set('about above after again along among because before been being between both cannot could does doing done each from have into most only other over same should some such than that their them there these they this through under using very were what when where which while with would your company companies enterprise corporation including'.split())

def document_terms(rows, limit=64):
    """Source-text lexical signatures, never model-generated claims or scores."""
    counter=Counter()
    for row in rows[:120]:
        words=set(w for w in re.findall(r'[a-z]{3,}', str(row.get('text','')).lower()) if w not in STOPWORDS)
        counter.update(words)
    return [w for w,_ in sorted(counter.items(), key=lambda p:(-p[1],p[0]))[:limit]]


def coverage(db, company_id):
    urls=set()
    entries=db.execute('SELECT source_url,domain,provenance FROM propositions WHERE company_id=?',(company_id,)).fetchall()
    for r in entries:
        if r['source_url']: urls.add(r['source_url'])
    acquired=db.execute('''SELECT DISTINCT s.url FROM acquired_sources s JOIN acquisition_jobs j ON j.id=s.job_id
            WHERE j.company_id=?''',(company_id,)).fetchall()
    urls.update(r['url'] for r in acquired)
    counts=db.execute('''SELECT COUNT(DISTINCT e.excerpt_sha256) n FROM acquisition_excerpts e JOIN acquired_sources s ON s.id=e.source_id
        JOIN acquisition_jobs j ON j.id=s.job_id WHERE j.company_id=? AND e.status!='rejected' ''',(company_id,)).fetchone()['n']
    substantive=db.execute('''SELECT COUNT(*) n FROM (SELECT DISTINCT s.sha256 FROM acquired_sources s
        JOIN acquisition_jobs j ON j.id=s.job_id WHERE j.company_id=?
        AND s.kind NOT IN ('sec-company-index','sec-filings-index'))''',(company_id,)).fetchone()['n']
    metadata=db.execute('''SELECT COUNT(*) n FROM (SELECT DISTINCT s.sha256 FROM acquired_sources s
        JOIN acquisition_jobs j ON j.id=s.job_id WHERE j.company_id=?
        AND s.kind IN ('sec-company-index','sec-filings-index'))''',(company_id,)).fetchone()['n']
    reviewed=db.execute('''SELECT COUNT(DISTINCT p.proposition_id) n FROM propositions p JOIN version_propositions vp
        ON vp.company_id=p.company_id AND vp.proposition_id=p.proposition_id JOIN versions v
        ON v.company_id=vp.company_id AND v.version=vp.version AND v.reviewed=1
        WHERE p.company_id=?''',(company_id,)).fetchone()['n']
    domains=len(set(r['domain'] for r in entries))
    return {'source_urls':len(urls), 'substantive_sources':substantive, 'metadata_indexes':metadata, 'classified_propositions':len(entries), 'reviewed_propositions':reviewed,
            'candidate_excerpts':counts, 'classified_domains':domains, 'reference':BASELINE.copy(),
            'note':'Counts indicate research coverage, not scientific quality, size, ethical standing or verification.'}
