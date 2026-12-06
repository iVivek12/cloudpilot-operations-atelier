import {useCallback,useEffect,useState} from 'react';
import {AlertTriangle,ArrowUpRight,ChevronRight,Play,ShieldCheck,Sparkles,X,Plus} from 'lucide-react';
import {api} from './lib/api';
import type {ActivityEvent,ContainersOverview,Incident,Investigation,K8sOverview,ObservabilityOverview,Release,TerraformPlan} from './lib/types';
import {Metrics,PageTitle,State,Table} from './ui';
import {AssignDialog} from './Overlays';

type Common={token:string;notify:(s:string)=>void};
const fmt=(iso:string)=>{const d=new Date(iso);return isNaN(d.getTime())?iso:d.toLocaleString()};

/** Loads data for a tab, exposing loading/error/reload. */
function useLoad<T>(token:string,fn:(t:string)=>Promise<T>){
 const [data,setData]=useState<T|null>(null),[error,setError]=useState(''),[loading,setLoading]=useState(true);
 const load=useCallback(async()=>{setLoading(true);setError('');try{setData(await fn(token));}catch(e){setError(e instanceof Error?e.message:'Unable to load data.');}finally{setLoading(false);}},[token]);
 useEffect(()=>{load()},[load]);
 return {data,error,loading,load,setData};
}
function Boundary({error,loading,data,retry,children}:{error:string;loading:boolean;data:unknown;retry:()=>void;children:React.ReactNode}){
 if(loading&&!data)return <div className="panel empty-state">Loading…</div>;
 if(error&&!data)return <div className="api-error"><AlertTriangle size={14}/>{error} <button className="link" onClick={retry}>Retry</button></div>;
 return <>{error&&<div className="api-error"><AlertTriangle size={14}/>{error}</div>}{children}</>;
}
const Demo=({what}:{what:string})=><div className="demo-ribbon"><span><i/> DEMO PROVIDER</span><b>Simulated {what}</b><small>Not connected to a live system · data is illustrative</small></div>;

export function KubernetesTab({token}:Common){
 const {data:d,error,loading,load}=useLoad<K8sOverview>(token,api.kubernetes);
 return <><PageTitle eyebrow="CONTAINER ORCHESTRATION / 03" title="Cluster intelligence." sub="Workloads, nodes and namespaces across your Kubernetes estate." action={<button className="btn secondary" onClick={load} disabled={loading}>Refresh</button>}/><Demo what="Kubernetes cluster"/>
 <Boundary error={error} loading={loading} data={d} retry={load}>{d&&<>
 <Metrics items={[['CLUSTER STATUS',d.cluster.status,d.cluster.version,d.cluster.name],['READY NODES',`${d.cluster.ready_nodes} / ${d.cluster.total_nodes}`,Math.round(d.cluster.ready_nodes/d.cluster.total_nodes*100)+'%','nodes schedulable'],['RUNNING PODS',String(d.cluster.running_pods),d.cluster.namespaces+' namespaces',d.pods.filter(p=>p.state==='Failed').length+' failed in sample'],['RESTARTS / 24H',String(d.cluster.restarts_24h).padStart(2,'0'),d.pods.filter(p=>p.restarts>0).length+' to review','across workloads']]}/>
 <div className="lower-grid"><section className="panel"><div className="kicker">NODE REGISTER / 007</div><h2>Worker pool</h2>{d.nodes.map(n=><div className="node" key={n.name}><b>{n.name}</b><span>Worker · {n.zone} · CPU {n.cpu_percent}% · Mem {n.memory_percent}% · {n.pods} pods</span><State value={n.state}/></div>)}</section>
 <section className="panel"><div className="kicker">NAMESPACE MAP / 008</div><h2>Workload distribution</h2>{d.namespaces.map(x=><div className="bar-row" key={x.name}><span>{x.name}</span><b>{x.pods} pods</b><div className="load"><i style={{width:x.pods/Math.max(...d.namespaces.map(n=>n.pods))*100+'%'}}/></div></div>)}</section></div>
 <Table title="Workload register" cols={['WORKLOAD','NAMESPACE','READY','CPU','MEMORY','RESTARTS','STATE']} rows={d.pods.map(p=>[p.name,p.namespace,p.ready,p.cpu,p.memory,String(p.restarts),p.state])}/>
 <Table title="Recent cluster events" cols={['TIME','OBJECT','REASON','MESSAGE','TYPE']} rows={d.events.map(e=>[e.time,e.object,e.reason,e.message,e.type])}/></>}</Boundary></>;
}

export function ContainersTab({token}:Common){
 const {data:d,error,loading,load}=useLoad<ContainersOverview>(token,api.containers);
 return <><PageTitle eyebrow="CONTAINER RUNTIME / 04" title="The container registry." sub="Runtime health, image provenance and resource consumption." action={<button className="btn secondary" onClick={load} disabled={loading}>Refresh</button>}/><Demo what="container inventory and image findings"/>
 <Boundary error={error} loading={loading} data={d} retry={load}>{d&&<>
 <Metrics items={[['ACTIVE CONTAINERS',String(d.summary.active),d.summary.running+' running',d.summary.stopped+' stopped'],['REGISTRY IMAGES',String(d.summary.images),'simulated','no live registry'],['IMAGE FINDINGS',String(d.summary.findings),d.findings.filter(f=>f.severity==='Critical').length+' critical',d.findings.filter(f=>f.severity==='High').length+' high'],['SCAN COVERAGE',d.summary.scan_coverage+'%','simulated','this month']]}/>
 <Table title="Runtime inventory" cols={['CONTAINER','IMAGE','HOST','CPU','MEMORY','STATE']} rows={d.containers.map(c=>[c.name,c.image,c.host,c.cpu,c.memory,c.state])}/>
 <Table title="Image findings" cols={['IMAGE','CVE','PACKAGE','FIXED IN','SEVERITY']} rows={d.findings.map(f=>[f.image,f.cve,f.package,f.fixed_in,f.severity])}/></>}</Boundary></>;
}

export function TerraformTab({token,notify}:Common){
 const {data:p,error,loading,load,setData}=useLoad<TerraformPlan>(token,api.terraformPlan);
 const [busy,setBusy]=useState(false);
 const decide=async(d:'Approved'|'Rejected')=>{setBusy(true);try{setData(await api.terraformDecision(token,d));notify(`Plan ${d.toLowerCase()} · apply not executed`);}catch(e){notify(e instanceof Error?e.message:'Unable to record decision');}finally{setBusy(false);}};
 const reset=async()=>{setBusy(true);try{setData(await api.terraformReset(token));notify('Review reset to pending');}catch(e){notify(e instanceof Error?e.message:'Unable to reset');}finally{setBusy(false);}};
 return <><PageTitle eyebrow="INFRASTRUCTURE AS CODE / 05" title="Infrastructure, defined." sub="Review proposed changes. Decisions are recorded only; terraform apply is never run." action={<button className="btn gold" onClick={load} disabled={loading}><Play size={13}/> Refresh plan</button>}/><Demo what="Terraform plan"/>
 <Boundary error={error} loading={loading} data={p} retry={load}>{p&&<>
 <Metrics items={[['PLAN',p.id,p.workspace,'workspace'],['REVIEW DECISION',p.decision,p.decided_by?'by '+p.decided_by:'awaiting review','apply not executed'],['RESOURCE CHANGES',`+${p.add} ~${p.change} −${p.destroy}`,'add / change / destroy','proposed'],['COST DELTA','+$'+p.cost_delta_usd.toFixed(2),'per month','estimate']]}/>
 <div className="lower-grid"><section className="panel"><div className="kicker">PLAN SUMMARY / 009</div><h2>Proposed infrastructure changes</h2>{[['Resources to add','+'+p.add],['Resources to change','~'+p.change],['Resources to destroy','−'+p.destroy],['Monthly cost delta','+$'+p.cost_delta_usd.toFixed(2)]].map(x=><div className="summary-line" key={x[0]}><span>{x[0]}</span><b>{x[1]}</b></div>)}
 <div className="summary-line"><span>Review decision</span><State value={p.decision}/></div>
 {p.decision==='Pending'?<><button className="btn gold full" disabled={busy} onClick={()=>decide('Approved')}>Approve plan</button><button className="btn secondary full" disabled={busy} onClick={()=>decide('Rejected')}>Reject plan</button></>:<button className="btn secondary full" disabled={busy} onClick={reset}>Reopen review</button>}
 <p className="drawer-note">{p.note}</p></section>
 <section className="panel"><div className="kicker">PLAN OUTPUT / 010</div><h2>Execution preview</h2><pre className="terminal">{p.output.join('\n')}</pre></section></div></>}</Boundary></>;
}

export function ObservabilityTab({token}:Common){
 const {data:d,error,loading,load}=useLoad<ObservabilityOverview>(token,api.observability);
 return <><PageTitle eyebrow="METRICS / LOGS / TRACES / 06" title="See the whole system." sub="A clear signal from every layer of the stack." action={<button className="btn secondary" onClick={load} disabled={loading}>Refresh</button>}/><Demo what="metrics and logs"/>
 <Boundary error={error} loading={loading} data={d} retry={load}>{d&&<>
 <Metrics items={[['REQUEST THROUGHPUT',(d.summary.throughput_rps/1000).toFixed(1)+'k/s','simulated','across services'],['P95 LATENCY',d.summary.p95_ms+' ms','simulated','over 24 hours'],['ERROR RATE',d.summary.error_rate+'%',d.summary.error_rate<1?'Within SLO':'Breaching SLO','target below 1%'],['30-DAY UPTIME',d.summary.uptime_30d+'%','SLO 99.9%','rolling']]}/>
 <Table title="Service-level objectives" cols={['SERVICE','UPTIME','P95','ERROR RATE','SLO','STATE']} rows={d.services.map(s=>[s.service,s.uptime+'%',s.p95_ms+' ms',s.error_rate+'%',s.slo+'%',s.state])}/>
 <section className="panel"><div className="kicker">SIGNAL STREAM / 011</div><h2>Application event stream</h2><pre className="terminal">{d.logs.map(l=>`${l.level.padEnd(5)} ${l.time} ${l.service} ${l.message}`).join('\n')}</pre></section></>}</Boundary></>;
}

export function IncidentsTab({token,notify,go,onChange}:Common&{go:(p:'AI Copilot')=>void;onChange:(i:Incident[])=>void}){
 const {data:list,error,loading,load,setData}=useLoad<Incident[]>(token,api.incidents);
 useEffect(()=>{if(list)onChange(list)},[list]);
 const update=async(i:Incident,payload:{status?:string;assignee?:string|null})=>{try{const u=await api.updateIncident(token,i.id,payload);setData(l=>(l||[]).map(x=>x.id===u.id?u:x));notify(`${u.id} updated`);}catch(e){notify(e instanceof Error?e.message:'Update failed');}};
 const [assigning,setAssigning]=useState<Incident|null>(null);
 const assign=(i:Incident)=>setAssigning(i);
 const open=(list||[]).filter(i=>i.status!=='Resolved');
 return <><PageTitle eyebrow="RELIABILITY OFFICE / 07" title="Respond with intent." sub="Prioritized incidents, clear ownership and a safe path to remediation." action={<button className="btn secondary" onClick={load} disabled={loading}>Refresh</button>}/>
 <Boundary error={error} loading={loading} data={list} retry={load}>{list&&<>
 <Metrics items={[['OPEN INCIDENTS',String(open.length).padStart(2,'0'),open.filter(i=>i.severity==='Critical').length+' critical',open.filter(i=>i.severity==='High').length+' high'],['ACKNOWLEDGED',String(list.filter(i=>i.status==='Acknowledged').length).padStart(2,'0'),'in progress','owner engaged'],['RESOLVED',String(list.filter(i=>i.status==='Resolved').length).padStart(2,'0'),'this session','demo workflow'],['UNASSIGNED',String(open.filter(i=>!i.assignee).length).padStart(2,'0'),'need an owner','open incidents']]}/>
 {list.map(x=><article className="incident" key={x.id}><div className="incident-icon">!</div><div><div className="incident-meta">{x.id} / {x.service.toUpperCase()} <b>{x.severity.toUpperCase()}</b> <State value={x.status}/></div><h3>{x.title}</h3><p>{x.summary}</p><p><small>Owner: <b>{x.assignee||'Unassigned'}</b></small></p>
 <div style={{display:'flex',gap:10,flexWrap:'wrap'}}>{x.status==='Open'&&<button className="link" onClick={()=>update(x,{status:'Acknowledged'})}>Acknowledge</button>}{x.status!=='Resolved'&&<button className="link" onClick={()=>assign(x)}>Assign owner</button>}{x.status!=='Resolved'?<button className="link" onClick={()=>update(x,{status:'Resolved'})}>Resolve</button>:<button className="link" onClick={()=>update(x,{status:'Open'})}>Reopen</button>}<button className="link" onClick={()=>go('AI Copilot')}><Sparkles size={13}/> Investigate with Copilot</button></div></div></article>)}</>}</Boundary>{assigning&&<AssignDialog incident={assigning} onClose={()=>setAssigning(null)} onAssign={who=>{update(assigning,{assignee:who});setAssigning(null)}}/>}</>;
}

type Msg={role:'assistant'|'user';text:string;inv?:Investigation};
export function CopilotTab({token,name,initials,notify}:Common&{name:string;initials:string}){
 const [messages,setMessages]=useState<Msg[]>([{role:'assistant',text:`Welcome, ${name}. Ask me to investigate an alert, explain a deployment, or surface operational risk.`}]);
 const [input,setInput]=useState(''),[busy,setBusy]=useState(false);
 const ask=async(q:string)=>{q=q.trim();if(!q||busy)return;setInput('');setBusy(true);setMessages(m=>[...m,{role:'user',text:q}]);
  try{const r=await api.investigate(token,q);setMessages(m=>[...m,{role:'assistant',text:r.finding,inv:r}]);}
  catch(e){setMessages(m=>[...m,{role:'assistant',text:e instanceof Error?e.message:'Investigation failed.'}]);notify('Investigation failed');}finally{setBusy(false);}};
 return <><PageTitle eyebrow="INTELLIGENCE LAYER / 08" title="An operator's second mind." sub="Correlate telemetry, logs and runbooks before taking action."/>
 <div className="copilot-grid"><section className="panel chat"><div className="chat-head"><div className="seal"><Sparkles size={16}/></div><div><b>CloudPilot Intelligence</b><small>Rule-based demo analysis · no live LLM connected</small></div><State value="Ready"/></div>
 <div className="messages">{messages.map((m,i)=><div className={'message '+m.role} key={i}><div className="message-avatar">{m.role==='assistant'?'✧':initials}</div><div>{m.text}
 {m.inv&&<><br/><b>Evidence</b><ul>{m.inv.evidence.map(e=><li key={e}>{e}</li>)}</ul><b>Recommended next steps</b><ul>{m.inv.next_steps.map(e=><li key={e}>{e}</li>)}</ul></>}
 <small>{m.role==='assistant'?'CLOUDPILOT INTELLIGENCE':'YOU'}</small></div></div>)}{busy&&<div className="message assistant"><div className="message-avatar">✧</div><div>Investigating…</div></div>}</div>
 <div className="prompt"><input value={input} onChange={e=>setInput(e.target.value)} onKeyDown={e=>e.key==='Enter'&&ask(input)} placeholder="Ask about a service, incident or deployment..."/><button onClick={()=>ask(input)} disabled={busy} aria-label="Send"><ArrowUpRight size={16}/></button></div></section>
 <aside className="panel"><div className="kicker">QUICK INVESTIGATIONS</div><h2>Start with a signal.</h2>{['Why did the Catalog Engine deployment fail?','Investigate CPU pressure on orders-worker-02','Summarize production health and risk','Find cost optimization opportunities'].map(q=><button className="suggestion" key={q} onClick={()=>ask(q)}>{q}<ChevronRight size={13}/></button>)}
 <div className="context"><div className="kicker">AVAILABLE CONTEXT</div>{[['Incident records','Demo API'],['Kubernetes events','Simulated'],['Service metrics and logs','Simulated'],['Image findings','Simulated']].map(x=><div key={x[0]}><span>{x[0]}</span><small>{x[1]}</small></div>)}</div></aside></div>
 <div className="safety"><ShieldCheck size={15}/><span><b>Human approval remains in control.</b> Recommendations are advisory. No command is executed against infrastructure.</span></div></>;
}

export const SERVICES=['Payments API','Catalog Engine','Identity Core','Orders Worker'];
export function ReleaseModal({token,notify,onClose,onCreated}:Common&{onClose:()=>void;onCreated:(r:Release)=>void}){
 const [service,setService]=useState(SERVICES[0]),[version,setVersion]=useState('v2.9.0'),[env,setEnv]=useState('Staging'),[busy,setBusy]=useState(false),[err,setErr]=useState('');
 const submit=async()=>{setBusy(true);setErr('');try{const r=await api.createRelease(token,{service,version:version.trim(),environment:env});onCreated(r);notify(`Release recorded: ${r.service} ${r.version}`);onClose();}catch(e){setErr(e instanceof Error?e.message:'Unable to create release');}finally{setBusy(false);}};
 return <div className="modal-bg" onMouseDown={e=>e.target===e.currentTarget&&onClose()}><div className="modal"><div className="modal-head"><div><div className="kicker">CONTROLLED ACTION</div><h2>Create a release record</h2></div><button onClick={onClose}><X size={16}/></button></div>
 <label>Service<select value={service} onChange={e=>setService(e.target.value)}>{SERVICES.map(s=><option key={s}>{s}</option>)}</select></label><label>Release version<input value={version} onChange={e=>setVersion(e.target.value)} placeholder="v1.2.3"/></label><label>Target environment<select value={env} onChange={e=>setEnv(e.target.value)}><option>Development</option><option>Staging</option><option>Production</option></select></label>
 {err&&<div className="auth-error"><AlertTriangle size={14}/>{err}</div>}<div className="modal-note"><ShieldCheck size={15}/> This records a release only. Nothing is deployed.</div><button className="btn gold full" onClick={submit} disabled={busy}>{busy?'Saving…':'Record release'} <ArrowUpRight size={14}/></button></div></div>;
}

export function ReleasesTab({releases,onCreate,onStatus}:{releases:Release[];onCreate:()=>void;onStatus:(r:Release,status:string)=>void}){
 return <><PageTitle eyebrow="RELEASE OFFICE / 09" title="Every release, accounted for." sub="A history of release records. Statuses are recorded by operators; nothing is deployed from here." action={<button className="btn gold" onClick={onCreate}><Plus size={13}/> Create release</button>}/>
 <section className="panel table-panel"><div className="panel-head"><div><div className="kicker">OPERATIONAL REGISTER</div><h2>Deployment ledger</h2></div><span className="count-label">{String(releases.length).padStart(2,'0')} RECORDS</span></div><div className="table-wrap"><table><thead><tr><th>SERVICE</th><th>VERSION</th><th>ENVIRONMENT</th><th>RELEASED BY</th><th>TIMESTAMP</th><th>STATE</th><th>UPDATE STATE</th></tr></thead><tbody>{releases.map(r=><tr key={r.id}><td>{r.service}</td><td className="mono">{r.version}</td><td>{r.environment}</td><td>{r.released_by}</td><td>{fmt(r.time)}</td><td><State value={r.status}/></td><td><select aria-label={`Update ${r.service} ${r.version} state`} value={r.status} onChange={e=>onStatus(r,e.target.value)}>{['Queued','Deploying','Healthy','Failed'].map(x=><option key={x}>{x}</option>)}</select></td></tr>)}</tbody></table></div></section>
 <section className="panel policy"><div className="kicker">RELEASE GOVERNANCE / 012</div><h2>Production release policy</h2><div className="policy-grid">{[['Approval required','Production promotions require an authorized reviewer.'],['Health verification','Traffic and service checks must pass before completion.'],['Rollback readiness','Previous stable artifact retained for controlled recovery.']].map(x=><div key={x[0]}><ShieldCheck size={16}/><b>{x[0]}</b><small>{x[1]}</small></div>)}</div></section></>;
}

export function ActivityTab({token}:Common){
 const {data:d,error,loading,load}=useLoad<ActivityEvent[]>(token,api.activity);
 return <><PageTitle eyebrow="AUDIT TRAIL / 10" title="The operational record." sub="Newest first. Records are stored in the database and persist across restarts." action={<button className="btn secondary" onClick={load} disabled={loading}>Refresh</button>}/>
 <Boundary error={error} loading={loading} data={d} retry={load}>{d&&<Table title="Recent activity" cols={['EVENT','ACTOR','SYSTEM','TIME','OUTCOME']} rows={d.map(a=>[a.event,a.actor,a.system,fmt(a.time),a.outcome])}/>}</Boundary></>;
}
