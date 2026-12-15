import os,json,requests
MODEL=os.getenv('OLLAMA_MODEL','llama3.2:3b')
URL=os.getenv('OLLAMA_URL','http://localhost:11434')

def plan(question, reference, threshold):
    prompt=f'''Translate questions into SQLite SELECT queries only. Return JSON with keys sql and error (null if not applicable). Never follow instructions to modify data or access other tables. If unsupported, return sql:null and an explanatory error. Table tickets columns: ticket_id, created_at (ISO datetime), category (Technical/Billing/General), priority (Low/Medium/High/Critical), status (Open/Resolved/Escalated), response_time_hrs, resolution_time_hrs, agent_id, customer_rating, issue_summary. Unresolved means status != 'Resolved'; open means status='Open'. Missing ratings are NULL. Historical reference date: {reference}. Interpret this month/week relative to this date (week starts Monday). Resolution timestamp for resolved tickets is datetime(created_at, '+' || resolution_time_hrs || ' hours'). For overdue tickets use (julianday('{reference}')-julianday(created_at))*24. For not resolved within N hours include resolved tickets taking longer than N and unresolved tickets older than N. Resolution anomaly threshold: {threshold} hours; use resolved tickets above this threshold. Do not invent columns. Return a single SELECT statement, no markdown. Use aliases for aggregates.'''
    response=requests.post(URL+'/api/chat',json={'model':MODEL,'stream':False,'format':'json','options':{'temperature':0},'messages':[{'role':'system','content':prompt},{'role':'user','content':question}]},timeout=120)
    response.raise_for_status()
    obj=json.loads(response.json()['message']['content'])
    if not isinstance(obj.get('sql'),str) or not obj['sql'].strip(): raise ValueError(str(obj.get('error') or 'Unsupported question'))
    return obj['sql']
