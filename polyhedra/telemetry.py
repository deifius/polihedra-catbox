"""Privacy-conscious research-operations telemetry.

Aggregate network calls by minute and initiator, not URL, IP, or browsing history.
The network worker itself always executes requests; attribution is to the user
who queued the job, or to the system scheduler for maintenance work.
"""
from contextlib import contextmanager, closing
from contextvars import ContextVar
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3
import time
from .commons import connect

_actor = ContextVar('cca_research_actor', default='system')
_pipeline = ContextVar('cca_research_pipeline', default='system')

@contextmanager
def attributed(user_id='system', pipeline='acquisition'):
    a = _actor.set(user_id or 'system')
    p = _pipeline.set(pipeline)
    try:
        yield
    finally:
        _actor.reset(a)
        _pipeline.reset(p)

def init_telemetry(db):
    db.executescript('''
    CREATE TABLE IF NOT EXISTS network_minute (
      minute TEXT NOT NULL, initiated_by TEXT NOT NULL,
      pipeline TEXT NOT NULL, host TEXT NOT NULL, outcome TEXT NOT NULL,
      requests INTEGER NOT NULL, response_bytes INTEGER NOT NULL,
      latency_ms INTEGER NOT NULL,
      PRIMARY KEY(minute,initiated_by,pipeline,host,outcome)
    );
    CREATE TABLE IF NOT EXISTS storage_samples (
      minute TEXT PRIMARY KEY, sqlite_bytes INTEGER NOT NULL,
      wal_bytes INTEGER NOT NULL, acquisition_bytes INTEGER NOT NULL,
      observation_bytes INTEGER NOT NULL, acquisition_files INTEGER NOT NULL,
      observation_files INTEGER NOT NULL,
      companies INTEGER NOT NULL, source_records INTEGER NOT NULL,
      unique_documents INTEGER NOT NULL, excerpts INTEGER NOT NULL,
      reported_passages INTEGER NOT NULL, acquired_jobs INTEGER NOT NULL,
      observed_jobs INTEGER NOT NULL
    );
    ''')
    db.commit()

def record_outbound(db_path,host,outcome,bytes_received=0,elapsed_ms=0):
    if not db_path: return
    minute=datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%MZ')
    try:
        with closing(connect(db_path)) as db, db:
            db.execute('''INSERT INTO network_minute VALUES(?,?,?,?,?,1,?,?)
                ON CONFLICT(minute,initiated_by,pipeline,host,outcome)
                DO UPDATE SET requests=requests+1,
                  response_bytes=response_bytes+excluded.response_bytes,
                  latency_ms=latency_ms+excluded.latency_ms''',
                (minute,str(_actor.get())[:128],str(_pipeline.get())[:40],host[:180],
                 outcome[:40],max(0,int(bytes_received)),max(0,int(elapsed_ms))))
    except (sqlite3.Error,OSError):
        # Collection must never prevent research or trigger retries.
        pass

def _folder_stats(path):
    count=total=0
    if path.is_dir():
        for file in path.iterdir():
            if file.is_file() and file.suffix=='.bin':
                count+=1;total+=file.stat().st_size
    return total,count

def storage_now(db,path):
    path=Path(path)
    acq,an=_folder_stats(path.parent/'acquisition-blobs')
    obs,on=_folder_stats(path.parent/'observation-blobs')
    def count(sql):
        try:return db.execute(sql).fetchone()[0]
        except sqlite3.OperationalError:return 0
    wal=Path(str(path)+'-wal')
    return {
        'sqlite_bytes':path.stat().st_size if path.is_file() else 0,
        'wal_bytes':wal.stat().st_size if wal.is_file() else 0,
        'acquisition_bytes':acq,'observation_bytes':obs,
        'acquisition_files':an,'observation_files':on,
        'companies':count('SELECT COUNT(*) FROM companies'),
        'source_records':count('SELECT COUNT(*) FROM acquired_sources'),
        'unique_documents':count('SELECT COUNT(DISTINCT sha256) FROM acquired_sources'),
        'excerpts':count('SELECT COUNT(*) FROM acquisition_excerpts'),
        'reported_passages':count("SELECT COUNT(*) FROM observed_leads WHERE exact_passage!=''"),
        'acquired_jobs':count('SELECT COUNT(*) FROM acquisition_jobs'),
        'observed_jobs':count('SELECT COUNT(*) FROM observed_jobs'),
    }

def sample_storage(db,path):
    metrics=storage_now(db,path)
    # Five-minute samples, max 14 days retained. No raw web URLs or IPs.
    now=datetime.now(timezone.utc)
    bucket=now.replace(minute=now.minute//5*5,second=0,microsecond=0).strftime('%Y-%m-%dT%H:%MZ')
    db.execute('''INSERT INTO storage_samples VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)
      ON CONFLICT(minute) DO UPDATE SET
      sqlite_bytes=excluded.sqlite_bytes,wal_bytes=excluded.wal_bytes,
      acquisition_bytes=excluded.acquisition_bytes,observation_bytes=excluded.observation_bytes,
      acquisition_files=excluded.acquisition_files,observation_files=excluded.observation_files,
      companies=excluded.companies,source_records=excluded.source_records,
      unique_documents=excluded.unique_documents,excerpts=excluded.excerpts,
      reported_passages=excluded.reported_passages,acquired_jobs=excluded.acquired_jobs,
      observed_jobs=excluded.observed_jobs''',(bucket,*metrics.values()))
    cutoff=(now-timedelta(days=14)).strftime('%Y-%m-%dT%H:%MZ')
    db.execute('DELETE FROM storage_samples WHERE minute<?',(cutoff,))
    db.execute('DELETE FROM network_minute WHERE minute<?',(cutoff,))
    db.commit()
    return metrics

def dashboard(db,path,actor=None,admin=False):
    storage=storage_now(db,path)
    since=(datetime.now(timezone.utc)-timedelta(minutes=60)).strftime('%Y-%m-%dT%H:%MZ')
    where='minute>=?'
    args=[since]
    if actor is not None:
        where+=' AND initiated_by=?';args.append(actor)
    # Bucket-level counts preserve visibility into bursts without a per-request log.
    results=[dict(r) for r in db.execute(f'''SELECT minute,pipeline,host,outcome,
           SUM(requests) AS requests,SUM(response_bytes) AS bytes,
           SUM(latency_ms) AS latency_ms FROM network_minute
           WHERE {where} GROUP BY minute,pipeline,host,outcome ORDER BY minute DESC LIMIT 300''',args)]
    now=datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%MZ')
    # Do not derive totals from the 300-row display cap: hosts and outcomes
    # can generate many rows in a single minute.
    totals=db.execute(f'''SELECT
        COALESCE(SUM(requests),0),
        COALESCE(SUM(CASE WHEN minute=? THEN requests ELSE 0 END),0)
        FROM network_minute WHERE {where}''',[now,*args]).fetchone()
    history=[dict(r) for r in db.execute('''SELECT * FROM storage_samples ORDER BY minute DESC LIMIT 150''')]
    response={'storage':storage,'total_disk_bytes':storage['sqlite_bytes']+storage['wal_bytes']+storage['acquisition_bytes']+storage['observation_bytes'],
            'outbound_last_minute':totals[1],
            'outbound_60m':totals[0],
            'network_minute':results,'storage_history':history,
            'attribution':('all' if admin else actor or 'aggregate'),
            'note':'Outbound requests are made by the server. Attribution is to the initiating signed-in user, or system/anonymous; not browser egress.'}
    if admin:
        # Only the administrator can see per-contributor pseudonymous IDs.
        response['per_initiator']=[dict(row) for row in db.execute('''
            SELECT minute, initiated_by, pipeline, SUM(requests) AS requests,
                SUM(response_bytes) AS bytes FROM network_minute WHERE minute>=?
            GROUP BY minute,initiated_by,pipeline ORDER BY minute DESC LIMIT 600''',(since,))]
    return response

def telemetry_coordinator(db_path,stop_event,interval=60):
    while not stop_event.is_set():
        try:
            with closing(connect(db_path)) as db:sample_storage(db,db_path)
        except (sqlite3.Error,OSError) as exc:print('Telemetry sampling error:',type(exc).__name__,flush=True)
        stop_event.wait(interval)
