import React,{useState,useEffect,useRef} from 'react'
import {createRoot} from 'react-dom/client'

const demo=DEMO, repo='https://github.com/Jadon0509/Relay-Support'
const orders={'R-1042':'Studio headphones','R-1043':'Desk microphone','R-1044':'USB audio hub'}
let py, token
async function api(path,options={}){
  const res=await fetch(path,{...options,headers:{'Content-Type':'application/json',Authorization:'Bearer '+(token||''),...options.headers}})
  const body=await res.json()
  if(!res.ok) throw Error(typeof body.detail==='string'?body.detail:'Request failed')
  return body
}
async function boot(){
  if(demo){
    const script=document.createElement('script')
    script.src='./runtime/pyodide.js'
    await new Promise((resolve,reject)=>{script.onload=resolve;script.onerror=reject;document.head.append(script)})
    py=await window.loadPyodide({indexURL:new URL('./runtime/',location.href).href})
    const code=await fetch('./relay.py')
    py.runPython(await code.text())
    return JSON.parse(sessionStorage.getItem('demo-state')||'null')
  }
  token=sessionStorage.getItem('session')
  if(token){
    try{return await api('/state')}catch(e){sessionStorage.removeItem('session')}
  }
  token=(await api('/session',{method:'POST'})).token
  sessionStorage.setItem('session',token)
  return null
}
function Mark({size=34}){
  return <svg width={size} height={size} viewBox="0 0 40 40" aria-hidden="true"><rect width="40" height="40" rx="13" fill="#113c38"/><path d="M10 24l7-13h6l-7 13zm8 5l8-15h5l-8 15z" fill="#b9f3c9"/></svg>
}
function Desk(){
  const [state,setState]=useState(null),[ready,setReady]=useState(false),[busy,setBusy]=useState(false)
  const [input,edit]=useState(''),[error,warn]=useState(''),[secret,key]=useState('')
  const stream=useRef(null),review=useRef(null)
  const history=state?.history||[],latest=history.at(-1),code=state?.order
  const reviews=Object.entries(state?.reviews||{}),pending=reviews.some(([,v])=>v==='pending')
  useEffect(()=>{boot().then(s=>{setState(s);setReady(true)}).catch(()=>warn('Unable to start. Check your connection and reload.'))},[])
  useEffect(()=>{stream.current.scrollTop=stream.current.scrollHeight},[state])
  async function act(type,text='',id=''){
    if(!ready||busy||(type==='chat'&&!text.trim()))return
    setBusy(true);warn('')
    try{
      let next
      if(demo){
        py.globals.set('request_data',JSON.stringify({type,text,state,code:id}))
        next=JSON.parse(py.runPython('browser(request_data)'))
        sessionStorage.setItem('demo-state',JSON.stringify(next))
      }else{
        next=type==='chat'?await api('/chat',{method:'POST',body:JSON.stringify({text})}):
          await api('/review',{method:'POST',headers:{'X-Reviewer':secret},body:JSON.stringify({code:id,action:type})})
      }
      setState(next);edit('');key('')
    }catch(e){warn(e.message)}
    finally{setBusy(false)}
  }
  const ask=q=>act('chat',q)
  return <><header><div className="brand"><Mark/>Relay<span>Customer support</span></div>
    <div className="flex"><span className="ready">{ready?(demo?'Browser demo':'Local API'):'Starting Python…'}</span><a href={repo}>GitHub ↗</a></div></header>
    <div className="shell"><main>
      <section><div className="bar flex spread"><div><h1>Support conversation</h1><small>Fictional store · No real payments</small></div>
      <button disabled={busy} onClick={()=>{sessionStorage.removeItem('demo-state');sessionStorage.removeItem('session');location.reload()}}>New chat</button></div>
      <div ref={stream} className="stream" role="log" aria-label="Conversation">
        <div className="msg"><Mark/><div className="bubble">Hi, I’m Relay. I can track an order, check store policies or request a refund review. Start with <b>R-1042</b> for a delivered order.</div></div>
        {history.map((turn,i)=><React.Fragment key={i}>
          {turn.text&&<div className="msg mine"><div className="bubble">{turn.text}</div></div>}
          <div className="msg"><Mark/><div className="bubble">{turn.answer}{turn.source&&<div className="source">Policy · {turn.source}</div>}</div></div>
        </React.Fragment>)}
      </div>
      <div className="compose"><div className="choices">
        {(code?['Return policy','Request refund','Refund timing','Talk to a human']:['Track R-1042','Track R-1043','Return policy','Damaged item']).map(q=>
          <button key={q} disabled={busy||!ready} onClick={()=>ask(q)}>{q}</button>)}
        {pending&&<button onClick={()=>review.current.scrollIntoView({block:'center'})}>View review ↓</button>}
      </div>
      <form onSubmit={e=>{e.preventDefault();ask(input)}}><input aria-label="Your message" value={input} maxLength={600} onChange={e=>edit(e.target.value)} placeholder="Ask about your order…"/>
        <button className="primary" disabled={busy||!ready}>{busy?'…':'Send ↑'}</button></form>
      {error&&<div className="warning" role="alert">{error}</div>}</div></section>
      <aside><div className="status">
        <svg width="170" height="170" viewBox="0 0 170 170" aria-hidden="true">{Array.from({length:11},(_,i)=><ellipse key={i} cx="85" cy="85" rx={22+i*5} ry="65" transform={'rotate('+i*14+' 85 85)'} stroke="#9cf8c3" fill="none"/>)}</svg>
        <div className="label">Order context</div><strong>{code||'Choose an order'}</strong>
        <p>{orders[code]||'Try a different order to compare outcomes.'}</p>
        <div className="orders">{Object.keys(orders).map(o=><button className={o===code?'on':''} disabled={busy||!ready} key={o} onClick={()=>ask('Track '+o)}>{o}</button>)}</div></div>
        <article><h2>Agent activity</h2>{latest?<ol className="trace">{latest.trace.map((x,i)=><li key={i}>{x}</li>)}</ol>:<small>Send a message to see the routing decision, tool calls and evidence used.</small>}</article>
        <article ref={review}><h2>Human review</h2><small>{demo?'Simulate a reviewer here. Decisions stay in this tab.':'A separate reviewer key is required.'}</small>
          {pending&&!demo&&<div className="review"><input type="password" autoComplete="off" placeholder="Reviewer key" aria-label="Reviewer key" value={secret} onChange={e=>key(e.target.value)}/></div>}
          {reviews.map(([id,value])=><div key={id} className="review"><b>{id}</b> · {value}
          {value==='pending'&&<><p>Verify unused condition before approval.</p><div className="flex"><button className="primary" disabled={busy} onClick={()=>act('approved','',id)}>Approve</button><button disabled={busy} onClick={()=>act('declined','',id)}>Decline</button></div></>}</div>)}
        </article>
      </aside>
    </main><footer><span>{demo?'Python in your browser · Extractive answers · Use fictional data only':'FastAPI · SQLite · Demo data'}</span><a href="https://jadon0509.github.io/">Harshit Singh Jadon ↗</a></footer></div></>
}
createRoot(document.getElementById('root')).render(<Desk/>)
