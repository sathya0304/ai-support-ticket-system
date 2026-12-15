from pathlib import Path
import sqlite3
import pandas as pd
import os

PATH = Path(os.getenv('TICKET_CSV', str(Path(__file__).parent / 'data/support_tickets.csv')))

def load_data(path=PATH):
    df = pd.read_csv(path).rename(columns={'resp_time_hrs':'response_time_hrs','resol_time_hrs':'resolution_time_hrs','cust_rating':'customer_rating'})
    cols = ['ticket_id','created_at','category','priority','status','response_time_hrs','resolution_time_hrs','agent_id','customer_rating','issue_summary']
    df = df[cols].copy()
    dates = pd.to_datetime(df.created_at, format='%d-%m-%Y %H:%M', errors='coerce')
    dates = dates.fillna(pd.to_datetime(df.created_at, format='%Y-%m-%d %H:%M', errors='coerce'))
    if dates.isna().any() or df.ticket_id.isna().any() or df.ticket_id.duplicated().any():
        raise ValueError('Invalid dates or duplicate/missing ticket IDs')
    df.created_at = dates
    for c in cols[5:7]+['customer_rating']:
        df[c] = pd.to_numeric(df[c], errors='raise')
    for c, values in {'status':['Open','Resolved','Escalated'],'priority':['Low','Medium','High','Critical'],'category':['Technical','Billing','General']}.items():
        if not df[c].isin(values).all(): raise ValueError(f'Invalid {c}')
    return df

def query(df, sql):
    with sqlite3.connect(':memory:') as conn:
        df.to_sql('tickets',conn,index=False)
        conn.execute('PRAGMA query_only=ON')
        allowed = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION}
        def authorize(action,a,b,c,d):
            if action not in allowed: return sqlite3.SQLITE_DENY
            if action == sqlite3.SQLITE_READ and a != 'tickets': return sqlite3.SQLITE_DENY
            if action == sqlite3.SQLITE_FUNCTION and (b or '').lower() not in {'count','avg','sum','min','max','round','date','datetime','strftime','julianday','coalesce','lower','upper','like','abs','nullif','total','trim','length','substr','ifnull'}: return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK
        conn.set_authorizer(authorize)
        calls = 0
        def budget():
            nonlocal calls
            calls += 1
            return int(calls > 2000)
        conn.set_progress_handler(budget,1000)
        cur = conn.execute(sql)
        if cur.description is None: raise ValueError('Expected a SELECT query')
        rows = cur.fetchmany(501)
        return {'columns':[x[0] for x in cur.description], 'rows':[list(r) for r in rows[:500]], 'truncated':len(rows)>500}
