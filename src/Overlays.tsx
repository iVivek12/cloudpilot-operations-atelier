import {useEffect,useMemo,useRef,useState} from 'react';
import {AlertTriangle,ArrowUpRight,Check,Search,ShieldCheck,X} from 'lucide-react';
import {api} from './lib/api';
import type {Incident,Project,Release,User,AwsResource} from './lib/types';

export type PageName='Overview'|'Pipelines'|'Infrastructure'|'Kubernetes'|'Containers'|'Terraform'|'Observability'|'Incidents'|'AI Copilot'|'Releases'|'Activity';
const PAGES:PageName[]=['Overview','Pipelines','Infrastructure','Kubernetes','Containers','Terraform','Observability','Incidents','AI Copilot','Releases','Activity'];

function Modal({title,kicker,onClose,children}:{title:string;kicker:string;onClose:()=>void;children:React.ReactNode}){
 useEffect(()=>{const h=(e:KeyboardEvent)=>e.key==='Escape'&&onClose();window.addEventListener('keydown',h);return()=>window.removeEventListener('keydown',h)},[onClose]);
 return <div className="modal-bg" onMouseDown={e=>e.target===e.currentTarget&&onClose()}><div className="modal" role="dialog" aria-modal="true"><div className="modal-head"><div><div className="kicker">{kicker}</div><h2>{title}</h2></div><button onClick={onClose} aria-label="Close"><X size={16}/></button></div>{children}</div></div>;
}

type Hit={key:string;group:string;label:string;sub?:string;run:()=>void};
export function CommandPalette({onClose,go,resources,incidents,releases,openResource}:{onClose:()=>void;go:(p:PageName)=>void;resources:AwsResource[];incidents:Incident[];releases:Release[];openResource:(r:AwsResource)=>void}){
 const [q,setQ]=useState(''),[sel,setSel]=useState(0),ref=useRef<HTMLInputElement>(null);
 useEffect(()=>{ref.current?.focus()},[]);
 const hits=useMemo(()=>{
  const all:Hit[]=[
   ...PAGES.map(p=>({key:'p'+p,group:'Pages',label:p,run:()=>go(p)})),
   ...resources.map(r=>({key:r.id,group:'Resources',label:r.name,sub:`${r.type} · ${r.region}`,run:()=>{go('Infrastructure');openResource(r)}})),
   ...incidents.map(i=>({key:i.id,group:'Incidents',label:`${i.id} · ${i.title}`,sub:i.status,run:()=>go('Incidents')})),
   ...releases.map(r=>({key:r.id,group:'Releases',label:`${r.service} ${r.version}`,sub:r.environment,run:()=>go('Releases')})),
  ];
  const t=q.trim().toLowerCase();
  return (t?all.filter(h=>(h.label+' '+(h.sub||'')).toLowerCase().includes(t)):all.filter(h=>h.group==='Pages')).slice(0,12);
 },[q,resources,incidents,releases]);
 useEffect(()=>setSel(0),[q]);
 const choose=(h?:Hit)=>{if(!h)return;onClose();h.run()};
 const onKey=(e:React.KeyboardEvent)=>{
  if(e.key==='Escape')onClose();
  else if(e.key==='ArrowDown'){e.preventDefault();setSel(s=>Math.min(hits.length-1,s+1))}
  else if(e.key==='ArrowUp'){e.preventDefault();setSel(s=>Math.max(0,s-1))}
  else if(e.key==='Enter')choose(hits[sel]);
 };
 return <div className="modal-bg palette-bg" onMouseDown={e=>e.target===e.currentTarget&&onClose()}><div className="palette" role="dialog" aria-modal="true" aria-label="Search">
  <div className="palette-input"><Search size={15}/><input ref={ref} value={q} onChange={e=>setQ(e.target.value)} onKeyDown={onKey} placeholder="Search pages, resources, incidents, releases…"/><kbd>ESC</kbd></div>
  <div className="palette-list">{hits.length===0&&<div className="empty-state">No results for “{q}”.</div>}
   {hits.map((h,i)=><button key={h.key} className={'palette-item '+(i===sel?'sel':'')} onMouseEnter={()=>setSel(i)} onClick={()=>choose(h)}><small>{h.group.toUpperCase()}</small><b>{h.label}</b>{h.sub&&<span>{h.sub}</span>}</button>)}</div></div></div>;
}

export function NotificationsPanel({incidents,onClose,go}:{incidents:Incident[];onClose:()=>void;go:(p:PageName)=>void}){
 const open=incidents.filter(i=>i.status!=='Resolved');
 return <><div className="aws-drawer-backdrop" style={{background:'transparent'}} onClick={onClose}/><div className="notif-panel"><div className="kicker">NOTIFICATIONS</div>
  {open.length===0?<div className="empty-state">You are all caught up.</div>:open.map(i=><button key={i.id} className="alert" onClick={()=>{onClose();go('Incidents')}}><i className={i.severity==='Critical'?'critical':'warning'}>{i.severity==='Critical'?'!':'△'}</i><span><b>{i.title}</b><small>{i.id} · {i.status}{i.assignee?` · ${i.assignee}`:''}</small></span></button>)}</div></>;
}

export function ProjectModal({token,onClose,onCreated}:{token:string;onClose:()=>void;onCreated:(p:Project)=>void}){
 const [name,setName]=useState(''),[description,setDescription]=useState(''),[environment,setEnvironment]=useState('development'),[busy,setBusy]=useState(false),[err,setErr]=useState('');
 const submit=async()=>{setBusy(true);setErr('');try{onCreated(await api.createProject(token,{name:name.trim(),description:description.trim()||null,environment}));onClose();}catch(e){setErr(e instanceof Error?e.message:'Unable to create project');}finally{setBusy(false);}};
 return <Modal kicker="WORKSPACE / PROJECT" title="Create a project" onClose={onClose}>
  <label>Project name<input value={name} onChange={e=>setName(e.target.value)} placeholder="e.g. Payments Platform" autoFocus/></label>
  <label>Description (optional)<input value={description} onChange={e=>setDescription(e.target.value)}/></label>
  <label>Environment<select value={environment} onChange={e=>setEnvironment(e.target.value)}><option value="development">Development</option><option value="staging">Staging</option><option value="production">Production</option></select></label>
  {err&&<div className="auth-error"><AlertTriangle size={14}/>{err}</div>}
  <button className="btn gold full" disabled={busy||name.trim().length<2} onClick={submit}>{busy?'Creating…':'Create project'} <ArrowUpRight size={14}/></button></Modal>;
}

export function ProfileModal({token,user,projects,onClose,onSaved,logout}:{token:string;user:User;projects:Project[];onClose:()=>void;onSaved:(u:User)=>void;logout:()=>void}){
 const [name,setName]=useState(user.full_name),[busy,setBusy]=useState(false),[msg,setMsg]=useState(''),[err,setErr]=useState('');
 const save=async()=>{setBusy(true);setErr('');setMsg('');try{onSaved(await api.updateProfile(token,name.trim()));setMsg('Profile updated.');}catch(e){setErr(e instanceof Error?e.message:'Unable to save');}finally{setBusy(false);}};
 return <Modal kicker="ACCOUNT / PROFILE" title="Your profile" onClose={onClose}>
  <div className="profile-detail"><span>EMAIL</span><b>{user.email}</b></div>
  <div className="profile-detail"><span>ACCOUNT ID</span><b>CP-{String(user.id).padStart(5,'0')}</b></div>
  <div className="profile-detail"><span>ACCOUNT STATUS</span><b>{user.is_active?'Active':'Disabled'}</b></div>
  <div className="profile-detail"><span>PROJECTS</span><b>{projects.length}</b></div>
  <label>Full name<input value={name} onChange={e=>setName(e.target.value)}/></label>
  {err&&<div className="auth-error"><AlertTriangle size={14}/>{err}</div>}{msg&&<div className="modal-note"><Check size={14}/> {msg}</div>}
  <button className="btn secondary full" disabled={busy||name.trim().length<2||name.trim()===user.full_name} onClick={save}>{busy?'Saving…':'Save changes'}</button>
  <button className="btn gold full" onClick={logout}>Sign out <ArrowUpRight size={14}/></button></Modal>;
}

export function ConnectionModal({onClose,message}:{onClose:()=>void;message?:string}){
 const steps=['Create a read-only IAM role in your AWS account','Add a trust policy for CloudPilot with an external ID','Attach read-only EC2, S3, RDS, VPC, CloudWatch and Cost Explorer permissions','Provide the role ARN (never access keys) when the live integration ships'];
 return <Modal kicker="PROVIDER CONNECTION / AWS" title="Connection requirements" onClose={onClose}>
  <p className="drawer-note">{message||'Demo mode is active. No AWS credentials are stored.'}</p>
  <ol className="req-list">{steps.map(s=><li key={s}>{s}</li>)}</ol>
  <div className="modal-note"><ShieldCheck size={15}/> The live integration is not built yet; this checklist is guidance only.</div>
  <button className="btn secondary full" onClick={onClose}>Close</button></Modal>;
}

export function AssignDialog({incident,onClose,onAssign}:{incident:Incident;onClose:()=>void;onAssign:(who:string)=>void}){
 const [who,setWho]=useState(incident.assignee||'');
 return <Modal kicker={`INCIDENT / ${incident.id}`} title="Assign owner" onClose={onClose}>
  <label>Owner<input value={who} onChange={e=>setWho(e.target.value)} placeholder="Name or team" autoFocus onKeyDown={e=>e.key==='Enter'&&onAssign(who.trim())}/></label>
  <div className="chips">{['On-call SRE','Platform team','Payments team','Security team'].map(c=><button key={c} className="chip" onClick={()=>setWho(c)}>{c}</button>)}</div>
  <button className="btn gold full" onClick={()=>onAssign(who.trim())}>{who.trim()?'Assign':'Clear owner'}</button></Modal>;
}
