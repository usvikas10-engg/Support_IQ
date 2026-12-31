import React, { useEffect, useMemo, useState, useRef } from 'react'
import { createRoot } from 'react-dom/client'
import {
  Activity, AlertCircle, ArrowDownToLine, ArrowRight, ArrowUpRight, BarChart3,
  BrainCircuit, CheckCircle2, ChevronLeft, ChevronRight, ChevronDown, CircleHelp,
  Clock3, Copy, Headphones, LayoutDashboard, Menu, MessageSquareText, Moon,
  Plus, RefreshCw, Search, ShieldCheck, Sparkles, Sun, Ticket, X, Inbox,
  Layers3, ListFilter, Zap, Check, ExternalLink
} from 'lucide-react'
import {
  Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, Legend, Pie, PieChart,
  ResponsiveContainer, Tooltip, XAxis, YAxis
} from 'recharts'
import './styles.css'

const CATEGORIES = ['Billing', 'Technical', 'Account', 'Orders', 'Feedback', 'General']
const PRIORITIES = ['High', 'Medium', 'Low']
const SENTIMENTS = ['Negative', 'Neutral', 'Positive']
const STATUSES = ['Open', 'In progress', 'Resolved']
const PALETTE = ['#7361ef','#4ba8f4','#24b6a5','#f2b65a','#ed86a1','#9aa7c2']
const DEPARTMENTS = {Billing:'Billing Support',Technical:'Engineering',Account:'Account Support',Orders:'Operations',Feedback:'Product Team',General:'Customer Care'}
const nav = [
  {id:'overview', title:'Overview', icon:LayoutDashboard},
  {id:'tickets', title:'All tickets', icon:Ticket},
  {id:'classify', title:'AI classifier', icon:Sparkles},
  {id:'analytics', title:'Analytics', icon:BarChart3},
  {id:'model', title:'Model insights', icon:BrainCircuit},
]
const sampleMessages = [
  {title:'Duplicate payment',customer:'Demo customer',description:'My card was charged twice for the same subscription. This is urgent and I need my money refunded immediately.'},
  {title:'Application unavailable',customer:'Demo customer',description:'The dashboard is completely down and our entire team cannot access the service. Please fix this critical outage urgently.'},
  {title:'Great delivery',customer:'Demo customer',description:'My package arrived ahead of schedule and in perfect condition. Thank you for the excellent delivery service!'}
]
const pct = (n,d) => d ? Math.round(n/d*100) : 0
const humanDate = (stamp, short=true) => new Date(stamp).toLocaleDateString(undefined,{month:'short',day:'numeric',...(short?{}:{year:'numeric'})})
const timeStr = stamp => new Date(stamp).toLocaleString(undefined,{dateStyle:'medium',timeStyle:'short'})
const slug = value => value.toLowerCase().replaceAll(' ','-')

async function api(path, options={}) {
  const response = await fetch('/api'+path, {
    ...options, headers:{'Content-Type':'application/json', ...options.headers}
  })
  const data = await response.json().catch(()=>({}))
  if(!response.ok) {
    let message = data.detail || 'Unable to complete your request.'
    if(Array.isArray(message)) message=message.map(x=>x.msg.replace('Value error, ','')).join(' ')
    throw new Error(message)
  }
  return data
}
function Pill({value,kind='status'}) {
  return <span className={'pill '+kind+' '+slug(value)}><span className="pill-dot"/>{value}</span>
}
function SectionTitle({title,subtitle,action}) {
  return <div className="section-heading"><div><h2>{title}</h2>{subtitle&&<p>{subtitle}</p>}</div>{action}</div>
}
function Empty({title='No tickets found',details='Try changing your filters.',children}) {
  return <div className="empty"><Inbox size={34} strokeWidth={1.5}/><h3>{title}</h3><p>{details}</p>{children}</div>
}
function Sidebar({page,setPage,open,mobileClose,theme,toggleTheme,online,stats}) {
  return <>
    {open&&<button className="mobile-backdrop" aria-label="Close navigation" onClick={mobileClose}/>}
    <aside className={'sidebar '+(open?'mobile-open':'')}>
      <div className="brand"><span className="brand-mark"><Headphones size={25}/><i/></span><div><strong>Support<span>IQ</span></strong><small>Intelligent support desk</small></div></div>
      <div className="workspace-label">WORKSPACE</div>
      <nav>{nav.map(n=><button key={n.id} onClick={()=>{setPage(n.id);mobileClose()}} className={'nav-item '+(page===n.id?'active':'')}><n.icon size={19} strokeWidth={1.8}/><span>{n.title}</span>{n.id==='tickets'&&stats?.status?.Open>0&&<span className="nav-count">{stats.status.Open}</span>}</button>)}</nav>
      <div className="sidebar-bottom">
        <div className="local-engine"><span className={'engine-led '+(online?'online':'')}/><div><strong>Local ML engine</strong><small>{online?'Ready · Offline inference':'Connecting…'}</small></div><ShieldCheck size={17}/></div>
        <button className="theme-toggle" onClick={toggleTheme}>{theme==='dark'?<Sun size={18}/>:<Moon size={18}/>}<span>{theme==='dark'?'Light appearance':'Dark appearance'}</span></button>
        <div className="sidebar-footer">SupportIQ <span>v2.0</span></div>
      </div>
    </aside>
  </>
}
function MetricCard({label,value,detail,icon:Icon,color}) {
  return <article className="metric-card"><div className="metric-top"><span>{label}</span><span className={'metric-icon '+color}><Icon size={20} strokeWidth={1.9}/></span></div><strong>{value}</strong><small>{detail}</small></article>
}
function TrendChart({stats}) {
  return <section className="panel trend-panel"><SectionTitle title="Ticket activity" subtitle="Received and resolved tickets over the last 7 days" action={<span className="period"><Clock3 size={14}/> Last 7 days</span>}/>
    <div className="chart-area"><ResponsiveContainer width="100%" height="100%">
      <AreaChart data={stats.trend} margin={{top:8,right:10,left:-22,bottom:0}}>
        <defs><linearGradient id="receivedFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#7865ed" stopOpacity={.23}/><stop offset="100%" stopColor="#7865ed" stopOpacity={.01}/></linearGradient></defs>
        <CartesianGrid strokeDasharray="3 4" vertical={false} stroke="var(--chart-grid)"/>
        <XAxis dataKey="label" tick={{fontSize:11,fill:'var(--muted)'}} tickLine={false} axisLine={false} dy={8}/>
        <YAxis allowDecimals={false} tick={{fontSize:11,fill:'var(--muted)'}} tickLine={false} axisLine={false}/>
        <Tooltip contentStyle={{borderRadius:10,background:'var(--panel)',border:'1px solid var(--border)',color:'var(--text)'}} labelStyle={{color:'var(--text)'}}/>
        <Area isAnimationActive={false} type="monotone" name="Received" dataKey="received" stroke="#7865ed" strokeWidth={2.6} fill="url(#receivedFill)" dot={{r:3,fill:'#7865ed',strokeWidth:0}} activeDot={{r:5}}/>
        <Area isAnimationActive={false} type="monotone" name="Resolved" dataKey="resolved" stroke="#23b6a3" strokeWidth={2.2} fill="transparent" dot={{r:3,fill:'#23b6a3',strokeWidth:0}}/>
      </AreaChart>
    </ResponsiveContainer></div>
    <div className="chart-key"><span><i style={{background:'#7865ed'}}/>Received</span><span><i style={{background:'#23b6a3'}}/>Resolved</span></div>
  </section>
}
function CategoryChart({stats}) {
  return <section className="panel category-panel"><SectionTitle title="Tickets by category" subtitle="Distribution across support teams"/>
    <div className="donut-wrap"><ResponsiveContainer width="100%" height="100%">
      <PieChart><Pie data={stats.categories} dataKey="value" nameKey="name" innerRadius="65%" outerRadius="91%" paddingAngle={2.5} cornerRadius={4} stroke="none" isAnimationActive={false}>{stats.categories.map((d,i)=><Cell key={d.name} fill={PALETTE[i]}/>)}</Pie><Tooltip contentStyle={{borderRadius:10,background:'var(--panel)',border:'1px solid var(--border)'}}/></PieChart>
    </ResponsiveContainer><div className="donut-center"><strong>{stats.total}</strong><small>Total tickets</small></div></div>
    <div className="category-key">{stats.categories.map((d,i)=><div key={d.name}><i style={{background:PALETTE[i]}}/><span>{d.name}</span><strong>{d.value}</strong></div>)}</div>
  </section>
}
function TicketsTable({tickets,onSelect,compact=false}) {
  if(!tickets.length) return <Empty/>
  return <div className="table-scroll"><table className="tickets-table"><thead><tr><th>Ticket / Customer</th><th>Category</th><th>Priority</th><th>Status</th>{!compact&&<th>Sentiment</th>}<th>Created</th><th><span className="sr-only">Details</span></th></tr></thead>
    <tbody>{tickets.map(t=><tr key={t.id} onClick={()=>onSelect(t)}>
      <td><button className="ticket-title" onClick={e=>{e.stopPropagation();onSelect(t)}}>{t.title}</button><div className="ticket-meta">{t.reference} <span>·</span> {t.customer}</div></td>
      <td><span className="category-text"><i style={{background:PALETTE[CATEGORIES.indexOf(t.category)]}}/>{t.category}</span></td>
      <td><Pill kind="priority" value={t.priority}/></td><td><Pill value={t.status}/></td>{!compact&&<td><Pill kind="sentiment" value={t.sentiment}/></td>}<td className="date-cell">{humanDate(t.created_at)}</td><td><ChevronRight size={16} className="row-arrow"/></td>
    </tr>)}</tbody></table></div>
}
function Overview({stats,tickets,onSelect,setPage,onNew}) {
  return <>
    <div className="page-heading"><div><div className="eyebrow"><span className="live-dot"/> SUPPORT DESK</div><h1>Overview</h1><p>Monitor tickets, track performance, and prioritize customer requests.</p></div><button className="primary-button" onClick={onNew}><Plus size={18}/> New ticket</button></div>
    <div className="metrics-grid">
      <MetricCard label="Total tickets" value={stats.total} detail="All recorded requests" icon={Ticket} color="purple"/>
      <MetricCard label="Open tickets" value={stats.status.Open} detail={stats.status['In progress']+' in progress'} icon={Inbox} color="blue"/>
      <MetricCard label="Resolved" value={stats.status.Resolved} detail={pct(stats.status.Resolved,stats.total)+'% resolution rate'} icon={CheckCircle2} color="teal"/>
      <MetricCard label="High priority" value={stats.high_priority} detail="Active tickets needing review" icon={AlertCircle} color="orange"/>
    </div>
    <div className="hero-grid"><TrendChart stats={stats}/><CategoryChart stats={stats}/></div>
    <section className="panel table-panel"><div className="table-header"><SectionTitle title="Recent tickets" subtitle="Latest requests in your support queue" action={<button className="text-button" onClick={()=>setPage('tickets')}>View all tickets <ArrowRight size={16}/></button>}/></div><TicketsTable tickets={tickets.slice(0,6)} compact onSelect={onSelect}/></section>
    {stats.demo_count>0&&<p className="bottom-note"><CircleHelp size={14}/> {stats.demo_count} fictional demo tickets are included. New tickets you create are saved separately in your local database.</p>}
  </>
}
function FilterSelect({label,values,value,onChange}) {
  return <label className="filter-select"><span className="sr-only">{label}</span><select aria-label={label} value={value} onChange={e=>onChange(e.target.value)}><option value="">All {label.toLowerCase()}</option>{values.map(v=><option key={v}>{v}</option>)}</select><ChevronDown size={15}/></label>
}
function exportCSV(tickets) {
  const cols=['reference','title','customer','description','category','priority','sentiment','department','status','created_at','is_demo']
  const protect=value=>{
    let str=String(value??'')
    if(/^[\s]*[=+\-@\t\r]/.test(str)) str="'"+str
    return '"'+str.replaceAll('"','""')+'"'
  }
  const csv='\uFEFF'+[cols.join(','),...tickets.map(t=>cols.map(k=>protect(t[k])).join(','))].join('\r\n')
  const link=document.createElement('a')
  link.href=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}))
  link.download='supportiq-tickets.csv'
  document.body.appendChild(link);link.click();link.remove()
  setTimeout(()=>URL.revokeObjectURL(link.href),1000)
}
function AllTickets({tickets,search,setSearch,onSelect,onNew,notify}) {
  const [status,setStatus]=useState(''),[category,setCategory]=useState(''),[priority,setPriority]=useState(''),[page,setPage]=useState(1)
  useEffect(()=>setPage(1),[search,status,category,priority])
  const filtered=useMemo(()=>tickets.filter(t=>(!search||[t.title,t.reference,t.description,t.customer,t.category].some(v=>v.toLowerCase().includes(search.trim().toLowerCase())))&&(!status||t.status===status)&&(!category||t.category===category)&&(!priority||t.priority===priority)),[tickets,search,status,category,priority])
  const count=10,max=Math.max(1,Math.ceil(filtered.length/count)),current=Math.min(page,max)
  return <>
    <div className="page-heading"><div><h1>All tickets</h1><p>Review, filter, and manage customer support requests.</p></div><div className="heading-actions"><button className="secondary-button" onClick={()=>{exportCSV(filtered);notify('Ticket CSV exported.')}}><ArrowDownToLine size={17}/> Export CSV</button><button className="primary-button" onClick={onNew}><Plus size={18}/> New ticket</button></div></div>
    <section className="panel table-panel">
      <div className="filter-bar"><div className="search-box"><Search size={17}/><input aria-label="Search tickets" placeholder="Search tickets…" value={search} onChange={e=>setSearch(e.target.value)}/></div><div className="filter-controls"><ListFilter size={17}/><FilterSelect label="statuses" values={STATUSES} value={status} onChange={setStatus}/><FilterSelect label="categories" values={CATEGORIES} value={category} onChange={setCategory}/><FilterSelect label="priorities" values={PRIORITIES} value={priority} onChange={setPriority}/><button className="text-button clear-button" onClick={()=>{setSearch('');setStatus('');setCategory('');setPriority('')}}>Clear</button></div></div>
      <TicketsTable tickets={filtered.slice((current-1)*count,current*count)} onSelect={onSelect}/>
      <div className="pagination"><span>{filtered.length?((current-1)*count+1)+'–'+Math.min(current*count,filtered.length):'0'} of {filtered.length} tickets</span><div><button className="icon-button" aria-label="Previous page" disabled={current===1} onClick={()=>setPage(current-1)}><ChevronLeft size={18}/></button><span>{current} / {max}</span><button className="icon-button" aria-label="Next page" disabled={current===max} onClick={()=>setPage(current+1)}><ChevronRight size={18}/></button></div></div>
    </section>
  </>
}
function Field({label,children,hint}) {return <label className="field"><span>{label}</span>{children}{hint&&<small>{hint}</small>}</label>}
function SelectField({label,value,values,onChange}) {
  return <Field label={label}><select aria-label={label} value={value} onChange={e=>onChange(e.target.value)}>{values.map(v=><option key={v}>{v}</option>)}</select></Field>
}
function Confidence({label,value}) {return <div className="confidence"><div><span>{label}</span><strong>{value>=.995?">99%":Math.round(value*100)+"%"}</strong></div><div className="confidence-track"><i style={{width:value*100+'%'}}/></div></div>}
async function copyText(text) {
  if(navigator.clipboard&&window.isSecureContext) return navigator.clipboard.writeText(text)
  const element=document.createElement('textarea');element.value=text;element.style.position='fixed';element.style.opacity='0';document.body.appendChild(element);element.select();const ok=document.execCommand('copy');element.remove();if(!ok)throw new Error('Copy failed.')
}
function Classifier({onSaved,notify}) {
  const [form,setForm]=useState({title:'',customer:'',description:''}),[result,setResult]=useState(null),[busy,setBusy]=useState(false),[error,setError]=useState('')
  const handleChange=(k,v)=>{setForm(f=>({...f,[k]:v}));setResult(null);setError('')}
  const analyze=async e=>{
    e.preventDefault();setBusy(true);setError('')
    try {setResult(await api('/predict',{method:'POST',body:JSON.stringify(form)}))} catch(err){setError(err.message)} finally{setBusy(false)}
  }
  const save=async()=>{
    setBusy(true);setError('')
    try{const t=await api('/tickets',{method:'POST',body:JSON.stringify({...form,category:result.category,priority:result.priority,sentiment:result.sentiment})});onSaved(t)}catch(err){setError(err.message)}finally{setBusy(false)}
  }
  return <>
    <div className="page-heading"><div><div className="eyebrow"><Sparkles size={15}/> MACHINE LEARNING</div><h1>AI ticket classifier</h1><p>Analyze a customer request, review the prediction, and create a ticket.</p></div></div>
    <div className="classifier-grid">
      <section className="panel form-panel"><SectionTitle title="Customer request" subtitle="Enter the details of a support inquiry."/>
        <form onSubmit={analyze}><fieldset disabled={busy}><Field label="Ticket subject"><input placeholder="e.g. Duplicate payment on subscription" required minLength={3} maxLength={120} value={form.title} onChange={e=>handleChange('title',e.target.value)}/></Field>
          <Field label="Customer name (optional)"><input placeholder="Name or customer reference" maxLength={100} value={form.customer} onChange={e=>handleChange('customer',e.target.value)}/></Field>
          <Field label="Message" hint={form.description.length+' / 4000 characters'}><textarea placeholder="Paste or type the customer’s request…" required minLength={5} maxLength={4000} rows={8} value={form.description} onChange={e=>handleChange('description',e.target.value)}/></Field>
          <button type="submit" className="primary-button full" disabled={!form.title.trim()||form.description.trim().length<5||busy}>{busy?<RefreshCw size={18} className="spin"/>:<Sparkles size={18}/>} {busy?'Working…':'Analyze ticket'}</button>
        </fieldset></form>
        <div className="sample-box"><span>Try an example</span><div>{sampleMessages.map(s=><button key={s.title} disabled={busy} onClick={()=>{setForm(s);setResult(null);setError('')}}>{s.title}<ArrowRight size={13}/></button>)}</div></div>
        {error&&<div role="alert" className="error-box"><AlertCircle size={18}/>{error}</div>}
      </section>
      <section className="panel result-panel"><SectionTitle title="Prediction results" subtitle="Review and adjust the model’s suggested labels." action={<span className="engine-chip"><span className="live-dot"/> Local inference</span>}/>
        {!result?<div className="prediction-placeholder"><div className="prediction-icon"><BrainCircuit size={39} strokeWidth={1.5}/></div><h3>Ready to analyze</h3><p>Submit a customer request to see its predicted category, urgency, and sentiment.</p></div>:<>
          <div className="prediction-department"><span>Assigned team</span><strong>{DEPARTMENTS[result.category]}</strong></div>
          <div className="prediction-fields"><SelectField label="Category" values={CATEGORIES} value={result.category} onChange={v=>setResult(r=>({...r,category:v, edited:true}))}/><SelectField label="Priority" values={PRIORITIES} value={result.priority} onChange={v=>setResult(r=>({...r,priority:v,edited:true}))}/><SelectField label="Sentiment" values={SENTIMENTS} value={result.sentiment} onChange={v=>setResult(r=>({...r,sentiment:v,edited:true}))}/></div>
          <div className="confidence-list"><h3>Original model scores</h3>{Object.entries(result.confidence).map(([k,v])=><Confidence key={k} label={k} value={v}/>)}</div>
          <div className="reply-box"><div><h3>Suggested reply</h3><button className="icon-button" aria-label="Copy suggested reply" onClick={()=>copyText(result.suggested_reply).then(()=>notify('Reply copied.')).catch(()=>notify('Unable to copy.'))}><Copy size={16}/></button></div><p>{result.suggested_reply}</p>{result.edited&&<small>Reply will update to match your labels when saved.</small>}</div>
          <button className="primary-button full" disabled={busy} onClick={save}><Check size={18}/> Save ticket</button>
          <small className="model-note">Scores reflect model preference, not verified accuracy. Review all predictions. Replies are category-based templates.</small>
        </>}
      </section>
    </div>
  </>
}
function Analytics({stats}) {
  const resolved=pct(stats.status.Resolved,stats.total)
  return <>
    <div className="page-heading"><div><h1>Analytics</h1><p>Understand workload, urgency and customer sentiment.</p></div></div>
    <div className="metrics-grid">
      <MetricCard label="Resolution rate" value={resolved+'%'} detail={stats.status.Resolved+' of '+stats.total+' resolved'} icon={CheckCircle2} color="teal"/>
      <MetricCard label="Active workload" value={stats.total-stats.status.Resolved} detail="Open and in progress" icon={Activity} color="purple"/>
      <MetricCard label="Negative sentiment" value={stats.sentiment[0].value} detail={pct(stats.sentiment[0].value,stats.total)+'% of all requests'} icon={MessageSquareText} color="orange"/>
      <MetricCard label="High priority" value={stats.high_priority} detail="Not yet resolved" icon={AlertCircle} color="blue"/>
    </div>
    <div className="hero-grid"><TrendChart stats={stats}/><CategoryChart stats={stats}/></div>
    <div className="analytics-grid">
      <section className="panel"><SectionTitle title="Priority breakdown" subtitle="All ticket urgency labels"/><div className="bar-chart"><ResponsiveContainer width="100%" height="100%"><BarChart data={stats.priority} margin={{left:-20,top:10,right:10}}><CartesianGrid vertical={false} strokeDasharray="3 4" stroke="var(--chart-grid)"/><XAxis dataKey="name" tickLine={false} axisLine={false} tick={{fill:'var(--muted)',fontSize:12}}/><YAxis allowDecimals={false} tickLine={false} axisLine={false} tick={{fill:'var(--muted)',fontSize:12}}/><Tooltip cursor={{fill:'var(--hover)'}} contentStyle={{background:'var(--panel)',border:'1px solid var(--border)',borderRadius:10}}/><Bar isAnimationActive={false} dataKey="value" name="Tickets" radius={[5,5,0,0]} maxBarSize={52}>{stats.priority.map((d,i)=><Cell key={d.name} fill={['#ed7474','#ecb34f','#41b99c'][i]}/>)}</Bar></BarChart></ResponsiveContainer></div></section>
      <section className="panel"><SectionTitle title="Customer sentiment" subtitle="Predicted or reviewed sentiment for all tickets"/><div className="sentiment-list">{stats.sentiment.map((s,i)=><div key={s.name} className="sentiment-stat"><div><span><i style={{background:['#ed7474','#94a2b8','#41b99c'][i]}}/>{s.name}</span><strong>{s.value} <small>({pct(s.value,stats.total)}%)</small></strong></div><div className="sentiment-track"><i style={{background:['#ed7474','#94a2b8','#41b99c'][i],width:pct(s.value,stats.total)+'%'}}/></div></div>)}</div></section>
    </div>
  </>
}
function ModelInsights({metrics}) {
  const [which, setWhich] = useState('original')
  const [target, setTarget] = useState('priority')
  if(!metrics) return <div className="panel loading">Loading model results…</div>
  const report = which === 'original' ? metrics : metrics.challenge
  const size = report.size || metrics.validation_size
  const active = report.results[target]
  const training = which==='original' ? metrics.training_size : metrics.dataset_size
  const originals = training - metrics.generated
  return <>
    <div className="page-heading">
      <div><h1>Model insights</h1><p>Compare both versions on the same synthetic tickets. All scoring runs locally.</p></div>
    </div>
    <section className="panel">
      <SectionTitle title="Validation performance" subtitle="Choose a set to compare accuracy and inspect errors."
        action={<div className="bench-switch" role="group" aria-label="Evaluation set">
          <button aria-pressed={which==='original'} onClick={()=>setWhich('original')}>Original · {metrics.validation_size}</button>
          <button aria-pressed={which==='challenge'} onClick={()=>setWhich('challenge')}>Extra · {metrics.challenge.size}</button>
        </div>}/>
      <div className="evaluation-grid">
        {Object.entries(report.results).map(([key,model])=>{
          const old = report.baseline[key]
          const diff = (model.correct-old.correct)/size*100
          return <article key={key} className="evaluation-card">
            <h3>{key}</h3>
            <strong>{(model.accuracy*100).toFixed(1)}<span>%</span></strong>
            <p>{model.correct} of {size} correct</p>
            <div className="confidence-track"><i style={{width:model.accuracy*100+'%'}}/></div>
            <div className="bench-old">v1 · {(old.accuracy*100).toFixed(1)}% <b>{diff>0?'+':''}{diff.toFixed(1)} pp</b></div>
            <small>Macro F1 · {model.macro_f1.toFixed(3)}</small>
          </article>
        })}
      </div>
      <p className="model-note">Differences are in percentage points (pp). The {size} tickets in this comparison were excluded from fitting the models being compared. These small synthetic sets do not establish accuracy on real customers.</p>
    </section>
    <section className="panel pipeline-panel">
      <SectionTitle title="Confusion matrix" subtitle="Each row shows the actual label. Each column shows the prediction. Highlighted cells are correct."
        action={<select className="matrix-select" aria-label="Matrix task" value={target} onChange={e=>setTarget(e.target.value)}>
          <option value="category">Category</option><option value="priority">Priority</option><option value="sentiment">Sentiment</option>
        </select>}/>
      <div className="table-scroll">
        <table className="matrix-v2" aria-label={target+' confusion matrix'}>
          <thead><tr><th scope="col">Actual ↓ / Predicted →</th>{active.labels.map(c=><th key={c} scope="col">{c}</th>)}</tr></thead>
          <tbody>{active.matrix.map((row,i)=><tr key={i}><th scope="row">{active.labels[i]}</th>{row.map((v,j)=><td key={j} className={i===j?'correct':v?'incorrect':''}>{v}</td>)}</tr>)}</tbody>
        </table>
      </div>
    </section>
    <section className="panel pipeline-panel">
      <SectionTitle title="How the models were trained"/>
      <p className="model-note">For this comparison, v1 used {originals} individually written examples. Version 2 added {metrics.generated.toLocaleString()} variations of 180 training scenarios. Category and priority use all {training.toLocaleString()} examples. Sentiment uses the shared vocabulary and only the {originals} individually written labels.</p>
      <p className="model-note">The app uses the extra-set configuration for new tickets. The {metrics.challenge.size} extra cases never enter training. Your saved tickets stay separate.</p>
      <div className="pipeline-flow">
        {[['Message','Subject and description',MessageSquareText],['Text features','Word and character TF-IDF, vocabulary signals',Layers3],['Logistic regression','Three classifiers',BrainCircuit],['Ticket routing','Review labels and assign team',CheckCircle2]].map(([title,desc,Icon],i)=>
          <React.Fragment key={title}>{i>0&&<ArrowRight className="pipeline-arrow" size={19}/>}<div><Icon size={23}/><strong>{title}</strong><small>{desc}</small></div></React.Fragment>)}
      </div>
    </section>
  </>
}
function TicketDrawer({ticket,onClose,onUpdated,notify}) {
  const [form,setForm]=useState({status:ticket.status,category:ticket.category,priority:ticket.priority,sentiment:ticket.sentiment}),[busy,setBusy]=useState(false),[error,setError]=useState('')
  useEffect(()=>{
    const fn=e=>{if(e.key==='Escape')onClose()};window.addEventListener('keydown',fn);return()=>window.removeEventListener('keydown',fn)
  },[onClose])
  const closeRef=useRef(null)
  useEffect(()=>{closeRef.current?.focus()},[])
  const changed=Object.keys(form).some(k=>form[k]!==ticket[k])
  const submit=async e=>{e.preventDefault();setBusy(true);setError('');try{onUpdated(await api('/tickets/'+ticket.id,{method:'PATCH',body:JSON.stringify(form)}));notify('Ticket updated.')}catch(err){setError(err.message)}finally{setBusy(false)}}
  return <div className="modal-overlay" onClick={onClose}><section className="drawer" role="dialog" aria-modal="true" aria-labelledby="ticket-heading" onClick={e=>e.stopPropagation()}>
    <div className="drawer-header"><div><div className="eyebrow">{ticket.reference} {ticket.is_demo&&' · DEMO TICKET'}</div><h2 id="ticket-heading">{ticket.title}</h2><p>{ticket.customer} · {timeStr(ticket.created_at)}</p></div><button ref={closeRef} className="icon-button" aria-label="Close ticket" onClick={onClose}><X size={21}/></button></div>
    <div className="drawer-content"><div className="drawer-message"><h3>Customer message</h3><p>{ticket.description}</p></div><form onSubmit={submit}><fieldset disabled={busy}><div className="drawer-form-grid">{[['status','Status',STATUSES],['category','Category',CATEGORIES],['priority','Priority',PRIORITIES],['sentiment','Sentiment',SENTIMENTS]].map(([key,label,values])=><SelectField key={key} label={label} value={form[key]} values={values} onChange={v=>setForm(f=>({...f,[key]:v}))}/>)}</div><div className="assignment"><Headphones size={20}/><div><small>Assigned team</small><strong>{DEPARTMENTS[form.category]}</strong></div></div><button className="primary-button full" type="submit" disabled={!changed||busy}>{busy?'Saving…':'Save changes'}</button></fieldset></form>
      {error&&<div className="error-box" role="alert">{error}</div>}
      <div className="reply-box"><div><h3>Suggested reply</h3><button className="icon-button" aria-label="Copy reply" onClick={()=>copyText(ticket.suggested_reply).then(()=>notify('Reply copied.')).catch(()=>notify('Unable to copy.'))}><Copy size={17}/></button></div><p>{ticket.suggested_reply}</p><small>Review the template before sending to a customer.</small></div>
      {!ticket.is_demo&&<div className="confidence-list"><h3>Model scores</h3>{['category','priority','sentiment'].filter(k=>ticket[k+'_confidence']>0).map(k=><Confidence key={k} label={k} value={ticket[k+'_confidence']}/>)}<small className="model-note">Scores are uncalibrated. Manually changed labels have no model score.</small></div>}
    </div>
  </section></div>
}
function App() {
  const [page,setPage]=useState('overview'),[tickets,setTickets]=useState([]),[stats,setStats]=useState(null),[metrics,setMetrics]=useState(null),[error,setError]=useState(''),[search,setSearch]=useState(''),[topQuery,setTopQuery]=useState(''),[selected,setSelected]=useState(null),[toast,setToast]=useState(''),[mobileOpen,setMobileOpen]=useState(false)
  const [theme,setTheme]=useState(()=>localStorage.getItem('supportiq-theme')==='dark'?'dark':'light')
  const toastTimer=useRef()
  const notify=message=>{setToast(message);clearTimeout(toastTimer.current);toastTimer.current=setTimeout(()=>setToast(''),3500)}
  const refresh=async()=>{try{let [t,s,m]=await Promise.all([api('/tickets'),api('/dashboard'),api('/model')]);setTickets(t);setStats(s);setMetrics(m);setError('');return true}catch(e){setError(e.message);return false}}
  useEffect(()=>{refresh();return()=>clearTimeout(toastTimer.current)},[])
  useEffect(()=>{document.documentElement.dataset.theme=theme;localStorage.setItem('supportiq-theme',theme)},[theme])
  const navigate=id=>{setPage(id);setMobileOpen(false);window.scrollTo({top:0})}
  const newTicket=()=>navigate('classify')
  const onSave=async t=>{navigate('tickets');setSearch('');setSelected(t);notify('Ticket created successfully.');await refresh()}
  const onUpdate=async t=>{setSelected(t);await refresh()}
  return <div className="app">
    <Sidebar page={page} setPage={navigate} open={mobileOpen} mobileClose={()=>setMobileOpen(false)} theme={theme} toggleTheme={()=>setTheme(t=>t==='dark'?'light':'dark')} online={Boolean(stats&&!error)} stats={stats}/>
    <main className="main">
      <header className="topbar"><div className="breadcrumb"><button className="icon-button mobile-menu" aria-label="Open navigation" onClick={()=>setMobileOpen(true)}><Menu size={22}/></button><span>Workspace</span><ChevronRight size={15}/><strong>{nav.find(n=>n.id===page)?.title}</strong></div><div className="topbar-right"><form className="top-search" onSubmit={e=>{e.preventDefault();setSearch(topQuery);navigate('tickets')}}><Search size={17}/><input aria-label="Search all tickets" value={topQuery} onChange={e=>setTopQuery(e.target.value)} placeholder="Search tickets…"/><span>↵</span></form><button className="icon-button refresh-button" title="Refresh data" aria-label="Refresh data" onClick={()=>refresh().then(ok=>notify(ok?'Data refreshed.':'Unable to refresh data.'))}><RefreshCw size={18}/></button><span className="top-divider"/><span className="avatar" title="Local workspace">SI</span></div></header>
      <div className="main-content">
        {error&&<div className="error-box"><AlertCircle size={18}/> {error} <button className="text-button" onClick={refresh}>Retry</button></div>}
        {!stats?<div className="panel loading"><RefreshCw size={23} className="spin"/><h3>{error?'Unable to connect':'Loading SupportIQ…'}</h3><p>Preparing your local workspace.</p></div>:<>
          {page==='overview'&&<Overview stats={stats} tickets={tickets} onSelect={setSelected} setPage={navigate} onNew={newTicket}/>}
          {page==='tickets'&&<AllTickets tickets={tickets} search={search} setSearch={setSearch} onSelect={setSelected} onNew={newTicket} notify={notify}/>}
          {page==='classify'&&<Classifier onSaved={onSave} notify={notify}/>}
          {page==='analytics'&&<Analytics stats={stats}/>}
          {page==='model'&&<ModelInsights metrics={metrics}/>}
        </>}
      </div>
    </main>
    {selected&&<TicketDrawer key={selected.id} ticket={selected} onClose={()=>setSelected(null)} onUpdated={onUpdate} notify={notify}/>}
    {toast&&<div className="toast" role="status"><CheckCircle2 size={19}/>{toast}<button className="icon-button" aria-label="Dismiss notification" onClick={()=>setToast('')}><X size={16}/></button></div>}
  </div>
}
createRoot(document.getElementById('root')).render(<App/>)
