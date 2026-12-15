from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
import gradio as gr
import pandas as pd
import requests
from database import load_data, query
from anomaly import detect
from llm import plan, URL, MODEL

app=FastAPI(title='AI Support Ticket Analytics')
df=load_data()
flags=detect(df)
class Question(BaseModel):
    question: str = Field(min_length=1,max_length=1000)

@app.get('/health')
def health():
    try:
        r=requests.get(URL+'/api/tags',timeout=3); r.raise_for_status()
        ready=any(m.get('name')==MODEL for m in r.json().get('models',[]))
    except (requests.RequestException,ValueError): ready=False
    return {'status':'ok' if ready else 'degraded','rows':len(df),'llm_ready':ready,'model':MODEL}

@app.get('/summary')
def summary():
    return {'total':len(df),'status':df.status.value_counts().to_dict(),'categories':df.category.value_counts().to_dict(),'reference_date':flags['as_of']}

@app.get('/anomalies')
def anomalies(): return flags

@app.post('/query')
def ask(body:Question):
    try:
        sql=plan(body.question,flags['as_of'],flags['iqr_threshold_hours'])
        return {'sql':sql,'as_of':flags['as_of'],**query(df,sql)}
    except requests.RequestException as e: raise HTTPException(503,'Ollama unavailable or timed out. Check model installation.') from e
    except (ValueError,TypeError,KeyError) as e: raise HTTPException(422,str(e)) from e
    except Exception as e: raise HTTPException(422,'Generated query could not be executed safely. Rephrase the question.') from e

def ui_query(question):
    try:
        result=ask(Question(question=question))
        return pd.DataFrame(result['rows'],columns=result['columns']),result['sql'],f"Reference: {result['as_of']} | Returned {len(result['rows'])} rows"
    except Exception as e: return pd.DataFrame(),'',str(getattr(e,'detail',e))

with gr.Blocks(title='AI Support Ticket Analytics') as demo:
    gr.Markdown(f'# AI Support Ticket Analytics\n**{len(df)} tickets** | Historical reference: {flags["as_of"]} | Local LLM: {MODEL}')
    with gr.Tab('Ask AI'):
        question=gr.Textbox(label='Ask a question',placeholder='How many tickets are currently open?')
        button=gr.Button('Run query',variant='primary')
        result=gr.Dataframe(label='Results',interactive=False)
        sql=gr.Code(language='sql',label='Generated SQL')
        message=gr.Textbox(label='Query status',interactive=False)
        button.click(ui_query,question,[result,sql,message])
        gr.Examples(['How many tickets are currently open?','Which agent has the lowest average customer rating?','What is the average customer rating for Technical category tickets?'],question)
    with gr.Tab('Anomalies'):
        gr.Markdown(f'Flagged tickets: **{flags["count"]}** | IQR upper fence: {flags["iqr_threshold_hours"]} hours')
        gr.Dataframe(pd.DataFrame(flags['tickets']),interactive=False)
    with gr.Tab('Overview'):
        gr.JSON(summary())
        gr.Dataframe(df.head(100),interactive=False)
app=gr.mount_gradio_app(app,demo,path='/ui')
