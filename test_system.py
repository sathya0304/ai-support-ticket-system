import pytest
import sqlite3
from database import load_data,query
from anomaly import detect

def test_count():
    df=load_data()
    assert query(df,'SELECT count(*) FROM tickets')['rows']==[[len(df)]]

def test_open():
    df=load_data()
    assert query(df,"SELECT count(*) FROM tickets WHERE status='Open'")['rows']==[[int(df.status.eq('Open').sum())]]

def test_write_blocked():
    with pytest.raises(sqlite3.DatabaseError): query(load_data(),'DELETE FROM tickets')

def test_anomalies():
    df=load_data(); result=detect(df)
    assert result['count']==len(result['tickets'])
    assert all(x['reasons'] for x in result['tickets'])
