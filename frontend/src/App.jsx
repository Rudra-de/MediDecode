import {rangeScale} from './rangeScale.mjs';
import React,{useEffect,useState}from'react';import{Routes,Route,NavLink,useNavigate,useParams}from'react-router-dom';import{Activity,LayoutDashboard,Upload,FileText,History,Brain,Settings,Shield,LogOut,Plus,ArrowUpRight,CheckCircle2,AlertTriangle,MinusCircle,Search,ChevronRight,Download,Trash2,HeartPulse,Menu,PanelLeftClose,LoaderCircle,UserRound,LockKeyhole,HelpCircle}from'lucide-react';import api from'./api';
const safe='This information is for educational purposes only and is not a medical diagnosis. Please consult a qualified healthcare professional for medical interpretation.';
const nav=[['Overview','/',LayoutDashboard],['Upload report','/upload',Upload],['Manual entry','/manual',Plus],['My reports','/reports',FileText],['Test history','/history',History],['AI explainer','/explainer',Brain]];
function App(){const[user,setUser]=useState(()=>JSON.parse(localStorage.getItem('user')||'null'));const[menu,setMenu]=useState(false);
const openButton=React.useRef(null), collapseButton=React.useRef(null)
function closeMenu(){
  setMenu(false)
  requestAnimationFrame(()=>openButton.current?.focus({preventScroll:true}))
}
useEffect(()=>{if(menu) collapseButton.current?.focus({preventScroll:true})},[menu])
const navg=useNavigate();function logout(){api.post('/auth/logout').catch(()=>{}).finally(()=>{localStorage.clear();setMenu(false);setUser(null);navg('/login');});}return <Routes><Route path="/login" element={<Auth signup={false} done={u=>setUser(u)}/>}/><Route path="/signup" element={<Auth signup done={u=>setUser(u)}/>}/><Route path="*" element={user?<div className={menu ? "shell menu-open" : "shell"} onKeyDown={event=>{
  if(menu && event.key==="Escape") closeMenu()
}}>
  {menu && <div className="menu-shade" aria-hidden="true" onClick={closeMenu}/>}
  <aside id="workspace-menu" aria-label="Main navigation" className={menu?'sidebar open':'sidebar'}>
    <div className="brand">
      <img className="brand-logo" src="/medidecode-logo.png" alt="MediDecode"/>
      <div>MediDecode</div>
      <button ref={collapseButton} className="close-menu" aria-label="Collapse menu" onClick={closeMenu}><PanelLeftClose size={20}/></button>
    </div>
    <nav aria-label="Workspace">
      <div className="workspace">Workspace</div>
      {nav.map(([label,path,Icon])=><NavLink onClick={closeMenu} end={path==='/'} className="navitem" to={path} key={path}>
        <Icon size={18}/>{label}{path==='/upload'&&<span className="navplus">+</span>}
      </NavLink>)}
    </nav>
    <nav aria-label="Preferences">
      <div className="workspace settings-label">Preferences</div>
      <NavLink className="navitem" onClick={closeMenu} to="/settings"><Settings size={18}/>Profile settings</NavLink>
      <NavLink className="navitem" onClick={closeMenu} to="/security"><Shield size={18}/>Security</NavLink>
    </nav>
    <div className="sidefoot">
      <div className="avatar">{user.name?.[0]?.toUpperCase()}</div>
      <div className="userline"><b>{user.name}</b><span>{user.email}</span></div>
      <button className="iconbtn" title="Log out" onClick={logout}><LogOut size={17}/></button>
    </div>
  </aside>
  <main className="main"><header className="topbar">
    <button ref={openButton} className="menu-toggle" aria-controls="workspace-menu" aria-expanded={menu} aria-label="Open menu" onClick={()=>setMenu(true)}><Menu size={21}/></button>
    <div className="crumb">Workspace <ChevronRight size={14}/> <b>Overview</b></div><div className="topright"><span className="secure"><span/> Secure & private</span><button className="avatar small" onClick={()=>navg('/settings')}>{user.name?.[0]?.toUpperCase()}</button></div></header><div className="content"><Routes><Route path="/" element={<Dashboard user={user}/>}/><Route path="/upload" element={<UploadPage/>}/><Route path="/manual" element={<ManualPage/>}/><Route path="/reports" element={<Reports/>}/><Route path="/history" element={<Reports history/>}/><Route path="/report/:id" element={<ReportDetail/>}/><Route path="/explainer" element={<Explainer/>}/><Route path="/settings" element={<SettingsPage user={user} update={setUser}/>}/><Route path="/security" element={<SettingsPage user={user} update={setUser} security/>}/></Routes></div><footer className="disclaimer">{safe}</footer></main></div>:<Auth signup={false} done={u=>setUser(u)}/>} /></Routes>}
function Auth({signup,done}){const[name,SN]=useState(''),[email,SE]=useState(''),[password,SP]=useState(''),[captcha,SC]=useState(''),[captchaId,CI]=useState(''),[captchaImage,IM]=useState(''),[error,E]=useState(''),[busy,B]=useState(false);const nav=useNavigate();const captchaError='Could not load CAPTCHA. Check that the API is running.';async function refreshCaptcha(){SC('');CI('');IM('');E(previous=>previous===captchaError?'':previous);try{const{data}=await api.get('/auth/captcha');CI(data.captcha_id);IM(data.image_data)}catch{E(captchaError)}}useEffect(()=>{refreshCaptcha()},[]);async function submit(e){e.preventDefault();E('');B(true);try{const{data}=await api.post(`/auth/${signup?'signup':'login'}`,{...(signup?{name}:{}),email,password,captcha_token:captcha,captcha_id:captchaId});localStorage.setItem('token',data.access_token);localStorage.setItem('user',JSON.stringify(data.user));done(data.user);nav('/');}catch(x){const detail=x.response?.data?.detail;E(typeof detail==='string'?detail:x.response?`Server returned HTTP ${x.response.status}. Check the backend terminal for details.`:'Could not reach the server. Check that the API is running.');refreshCaptcha();}finally{B(false)}}return <div className="authpage"><div className="authcard"><div className="brand authbrand"><img className="brand-logo" src="/medidecode-logo.png" alt="MediDecode"/><div>MediDecode</div></div><h1>{signup?'Create your account':'Welcome back'}</h1><p className="muted">Understand your lab results with confidence.</p><form onSubmit={submit}>{signup&&<label>Full name<input required value={name} onChange={e=>SN(e.target.value)} placeholder="Your name"/></label>}<label>Email address<input type="email" required value={email} onChange={e=>SE(e.target.value)} placeholder="you@example.com"/></label><label>Password<input type="password" minLength="10" required value={password} onChange={e=>SP(e.target.value)} placeholder="At least 10 characters"/></label><div className="captcha-block"><label htmlFor="captcha-answer">CAPTCHA verification</label><div className="captcha-row">{captchaImage?<img src={captchaImage} alt="Five digit CAPTCHA challenge" className="captcha-image"/>:<span className="captcha-placeholder">Loading CAPTCHAâ€¦</span>}<button className="secondary captcha-refresh" type="button" onClick={refreshCaptcha} aria-label="Get a new CAPTCHA">â†»</button></div><input id="captcha-answer" required inputMode="numeric" pattern="[0-9]{5}" maxLength="5" value={captcha} onChange={e=>SC(e.target.value.replace(/\D/g,'').slice(0,5))} placeholder="Enter the 5 digits"/><small>Enter the five numbers shown above. The challenge expires in 5 minutes.</small></div>{error&&<div className="error">{error}</div>}<button className="primary full" disabled={busy||!captchaImage}>{busy&&<LoaderCircle className="spin" size={17}/>} {signup?'Create account':'Sign in'} <ChevronRight size={17}/></button></form><p className="auth-switch">{signup?'Already have an account?':'New to MediDecode?'} <a href={signup?'/login':'/signup'}>{signup?'Sign in':'Create account'}</a></p><div className="auth-safe"><Shield size={15}/> Your health information stays private and secure</div></div><div className="auth-aside"><div className="aside-orb"><HeartPulse size={44}/></div><h2>MediDecode for your health journey.</h2><p>Medical results can feel overwhelming. Get straightforward explanations to help you have more informed conversations with your care team.</p><div className="aside-note">Educational support, always. Medical decisions belong with your healthcare professional.</div></div></div>}
function useData(){const[data,D]=useState(null),[error,E]=useState(''),[loading,L]=useState(true);async function load(){L(true);try{D((await api.get('/reports')).data);E('')}catch(x){E(x.response?.data?.detail||'Could not load reports.')}finally{L(false)}}useEffect(()=>{load()},[]);return{data,error,loading,reload:load}}
const resultBarColors = new Map([
  ['rbc count', '#EF5350'],
  ['wbc count', '#8B5CF6'],
  ['platelets', '#3B82F6'],
  ['mcv', '#14B8A6'],
  ['fasting glucose', '#F59E0B'],
  ['total cholesterol', '#06B6D4'],
])

function ResultsOverview({rows}) {
  return <ul className="overview-list">
    {rows.slice(0,8).map((row,index)=>{
      const name = row.test_name || 'Unnamed test'
      const color = resultBarColors.get(name.trim().toLowerCase()) ?? '#4e8bfa'
      const scale = rangeScale(row.value,row.reference_range)
      return <li key={index} style={{'--test-color':color}}>
        <div className="overview-test">
          <strong>{name}</strong>
          <span>{row.value?.toLocaleString('en-US',{maximumSignificantDigits:15}) ?? 'Unavailable'} {row.unit}</span>
        </div>
        <div className="overview-scale">
          {scale && <div className="overview-track" aria-hidden="true">
            <i style={{left:scale.start+'%',width:(scale.end-scale.start)+'%'}}/>
            <b style={{left:scale.point+'%'}}/>
          </div>}
          <span>{row.reference_range ? 'Ref. '+row.reference_range : 'No reference range'}</span>
        </div>
      </li>
    })}
  </ul>
}

function Dashboard({user}){const{data,reports,error,loading}=useData();const rows=data||[];const stats={reports:rows.length,tests:rows.reduce((a,r)=>a+(r.test_count||0),0)};const[detail,setDetail]=useState([]);useEffect(()=>{Promise.all(rows.slice(0,8).map(r=>api.get(`/reports/${r.id}`).then(x=>x.data.test_results).catch(()=>[]))).then(a=>setDetail(a.flat()))},[rows.length]);const count=s=>detail.filter(x=>x.status===s).length;return <><div className="welcome"><div><div className="eyebrow">MONDAY, YOUR HEALTH AT A GLANCE</div><h1>Good to see you, {user.name?.split(' ')[0]} <span><HeartPulse size={22} aria-hidden="true" style={{display:"inline-block",verticalAlign:"middle"}}/></span></h1><p>Here&rsquo;s a clear picture of your recent lab activity.</p></div><NavLink className="primary" to="/upload"><Plus size={17}/> Upload a report</NavLink></div>{error&&<div className="error">{error}</div>}<div className="statgrid"><Stat icon={FileText} title="Total reports" val={stats.reports} tone="blue" hint="Across your account"/><Stat icon={Activity} title="Tests analyzed" val={stats.tests} tone="mint" hint="From your reports"/><Stat icon={CheckCircle2} title="Within range" val={count('normal')} tone="green" hint="Using supplied ranges"/><Stat icon={AlertTriangle} title="Outside range" val={count('high')+count('low')} tone="amber" hint="Review with your clinician"/></div><div className="dashboardgrid"><section className="panel chartpanel"><div className="panelhead"><div><h2>Results overview</h2><p>Coloured dots show results. Shaded bands show reference ranges.</p></div><NavLink to="/history" className="textlink">View history <ArrowUpRight size={15}/></NavLink></div>{detail.length?<ResultsOverview rows={detail}/>:<Empty loading={loading} title="Your results will appear here" desc="Upload a report or add a test manually to get started."/>}</section><section className="panel activitypanel"><div className="panelhead"><div><h2>Recent activity</h2><p>Your latest reports</p></div><NavLink to="/reports" className="circlelink"><ArrowUpRight size={17}/></NavLink></div>{rows.length?rows.slice(0,4).map(r=><NavLink className="activityrow" to={`/report/${r.id}`} key={r.id}><div className="fileicon"><FileText size={18}/></div><div className="activitycopy"><b>{r.name}</b><span>{new Date(r.created_at).toLocaleDateString()} Â· {r.test_count||0} tests</span></div><Status status={r.status==='analyzed'?'normal':'not_available'}/></NavLink>):<Empty loading={loading} title="No reports yet" desc="Your uploaded reports will show here."/>}</section></div><div className="safetybanner"><div className="safetyicon"><Shield size={19}/></div><div><b>Your results, in context</b><p>Reference ranges vary between labs and people. Always use the ranges shown on your report and discuss results with your healthcare professional.</p></div><NavLink to="/explainer" className="textlink">How it works <ChevronRight size={15}/></NavLink></div></>}
function Stat({icon:Icon,title,val,tone,hint}){return <div className="stat"><div className={`staticon ${tone}`}><Icon size={18}/></div><div className="statlabel">{title}</div><div className="statval">{val}</div><div className="stathint">{hint}</div></div>}
function Empty({loading,title,desc}){return <div className="empty">{loading?<LoaderCircle className="spin"/>:<FileText size={24}/>}<b>{title}</b><span>{desc}</span></div>}
function Status({status}){const map={normal:['Normal',CheckCircle2],high:['High',AlertTriangle],borderline:['Borderline',AlertTriangle],low:['Low',MinusCircle],not_available:['Not available',MinusCircle]};const[label,Icon]=map[status]||map.not_available;return <span className={`badge ${status}`}><Icon size={13}/>{label}</span>}
function UploadPage(){const[file,F]=useState(null),[drag,D]=useState(false),[busy,B]=useState(false),[error,E]=useState(''),[result,R]=useState(null),[ai,A]=useState(null);async function run(){if(!file)return;B(true);E('');A(null);try{const form=new FormData();form.append('file',file);R((await api.post('/reports/upload',form,{headers:{'Content-Type':'multipart/form-data'}})).data);}catch(x){E(x.response?.data?.detail||'Upload failed.');}finally{B(false)}}async function ask(){if(!result?.test_results?.length)return;E('');try{A((await api.post('/explanations',{report_id:result.id,results:result.test_results})).data)}catch(x){E(x.response?.data?.detail||'Could not generate explanations.')}}return <><PageTitle kicker="LAB REPORTS" title="Upload a report" sub="Add a PDF to extract results, compare supplied ranges, and prepare questions for your clinician."/><WorkflowFlow file={file} result={result} ai={ai} busy={busy}/><div className="uploadlayout"><section className="panel uploadpanel"><div className="uploadzone" onDragOver={e=>{e.preventDefault();D(true)}} onDragLeave={()=>D(false)} onDrop={e=>{e.preventDefault();D(false);const f=e.dataTransfer.files?.[0];if(f?.type==='application/pdf'&&f.size<=10*1024*1024){F(f);R(null);A(null);E('')}else E('Choose a PDF file no larger than 10 MB.')}}><div className="upload-icon"><Upload size={23}/></div><h2>Drop your lab report here</h2><p>PDF files up to 10 MB</p><label className="secondary choose">Browse files<input hidden type="file" accept="application/pdf,.pdf" onChange={e=>{const f=e.target.files?.[0];if(f&&f.size<=10*1024*1024){F(f);R(null);A(null);E('')}else E('Choose a PDF file no larger than 10 MB.')}}/></label><span className="fineprint">Your report is stored privately in your account.</span></div>{file&&<div className="selectedfile"><div className="fileicon"><FileText/></div><div><b>{file.name}</b><span>{(file.size/1024/1024).toFixed(2)} MB</span></div><button className="iconbtn" onClick={()=>F(null)}><X size={17}/></button></div>}{error&&<div className="error">{error}</div>}<button className="primary full analyze" disabled={!file||busy} onClick={run}>{busy?<><LoaderCircle className="spin"/> Extracting resultsâ€¦</>:<>Analyze report <ArrowUpRight size={16}/></>}</button></section><aside className="panel uploadhelp"><div className="helpicon"><Shield/></div><h3>Private by design</h3><p>Your reports are accessible only through your authenticated account.</p><hr/><h3>How it works</h3><ol><li>We extract test names, results, units and printed ranges.</li><li>We compare results only to ranges printed on this report.</li><li>AI can explain results and suggest questions for your clinician.</li></ol></aside></div>{result&&<Results result={result} ai={ai} ask={ask}/>}</>}
function WorkflowFlow({file,result,ai,busy}){const tests=result?.test_results||[];const steps=[{icon:Upload,title:'1. Upload report',desc:'PDF upload or manual test entry.',done:Boolean(file||result)},{icon:FileText,title:'2. Extract report data',desc:'Read test names, values, units and ranges.',done:Boolean(result)},{icon:Brain,title:'3. AI analysis',desc:ai?'Plain language explanations are ready.':result?'Run Explain results to request an explanation.':'Available after extraction.',done:Boolean(ai)},{icon:Activity,title:'4. Identify abnormal values',desc:'Compare only with ranges printed on the report.',done:Boolean(result)},{icon:HelpCircle,title:'5. Prepare doctor questions',desc:ai?'Questions are included with the explanation.':'Generated with the AI explanation.',done:Boolean(ai)},{icon:CheckCircle2,title:'6. Display final results',desc:result&&ai?'Results and explanation are ready to review.':result?'Extracted values are shown below; AI explanation is still pending.':'Your results appear here after analysis.',done:Boolean(result&&ai)}];let active=busy?1:!file?0:!result?1:!ai?2:5;return <section className="workflow-panel"><div className="workflow-heading"><div><span className="eyebrow">YOUR REPORT JOURNEY</span><h2>From upload to clear next steps</h2></div><span className="workflow-progress">{ai?'Explanation ready':result?'Results extracted':file?'Ready to analyze':'6 steps'}</span></div><div className="workflow-grid">{steps.map((step,i)=>{const Icon=step.icon;const state=step.done?'done':i===active?'active':'pending';return <div className={`workflow-step ${state}`} key={step.title}><div className="workflow-icon"><Icon size={18}/></div><div className="workflow-step-copy"><b>{step.title}</b><span>{step.desc}</span></div>{step.done&&<CheckCircle2 className="workflow-check" size={15}/>}</div>})}</div></section>}
function Results({result,ai,ask}){return <section className="panel results"><div className="panelhead"><div><h2>Extracted results</h2><p>{result.name} Â· {result.test_results.length} identified tests</p></div><button className="secondary" onClick={ask} disabled={!result.test_results.length}> <Brain size={16}/> Explain results</button></div>{result.test_results.length?<ResultTable rows={result.test_results}/>:<Empty title="No structured results found" desc="The report is saved. Enter values manually if needed."/>}{ai&&<div className="aioutput">{ai.explanations.map((x,i)=><div key={i}><h3>{x.test_name}</h3><p>{x.result_meaning}</p><b>Questions for your doctor</b><ul>{x.doctor_questions?.map(q=><li key={q}>{q}</li>)}</ul></div>)}</div>}<div className="disclaimer inline">{safe}</div></section>}
function ResultStatus({row}) {
  const scale = rangeScale(row.value, row.reference_range)
  const badge = <Status status={row.status}/>
  if (!scale) return <div className="result-status">{badge}</div>
  const {point, start, end, low, high} = scale
  return <div className="result-status">
    <div className="range-caption">{badge}<strong>{row.value.toLocaleString('en-US',{maximumSignificantDigits:15})}</strong></div>
    <div className="range-track" role="img" aria-label={`Result ${row.value} ${row.unit || ''}, reference ${row.reference_range}`}>
      <span className="range-band" style={{left:start+'%',width:(end-start)+'%'}}/>
      <span className="range-dot" style={{left:point+'%'}}/>
    </div>
    <div className="range-ticks" aria-hidden="true">{end-start < 36 ? row.reference_range : <>
      {low !== null && <span style={{left:start+'%'}}>{low.toLocaleString('en-US',{maximumSignificantDigits:15})}</span>}
      {high !== null && <span style={{left:end+'%'}}>{high.toLocaleString('en-US',{maximumSignificantDigits:15})}</span>}</>}
    </div>
  </div>
}
function ResultTable({rows}){return <div className="tablewrap"><table><thead><tr><th>Test name</th><th>Result</th><th>Unit</th><th>Reference range</th><th>Status &amp; range<div className="range-key"><span>Reference</span><span>Result</span></div></th></tr></thead><tbody>{rows.map((r,i)=><tr key={i}><td><b>{r.test_name}</b></td><td>{r.value??'â€”'}</td><td>{r.unit||'â€”'}</td><td>{r.reference_range||'Not provided'}</td><td><ResultStatus row={r}/></td></tr>)}</tbody></table></div>}
function ManualPage(){const[v,V]=useState({test_name:'',value:'',unit:'',reference_range:'',notes:''}),[busy,B]=useState(false),[error,E]=useState(''),[saved,S]=useState(null);function change(e){V({...v,[e.target.name]:e.target.value})}async function submit(e){e.preventDefault();B(true);E('');try{S((await api.post('/reports/manual',{...v,value:Number(v.value)})).data)}catch(x){E(x.response?.data?.detail||'Could not save test.')}finally{B(false)}}return <><PageTitle kicker="MANUAL ENTRY" title="Add a test result" sub="Enter values exactly as they appear on your report. A reference range is optional."/><WorkflowFlow file={saved?true:null} result={saved?{test_results:[saved.test_result]}:null} ai={null} busy={busy}/><section className="panel formpanel"><form onSubmit={submit} className="formgrid"><label className="span2">Test name<input required maxLength="120" name="test_name" value={v.test_name} onChange={change} placeholder="e.g. Hemoglobin"/></label><label>Test value<input required type="number" step="any" name="value" value={v.value} onChange={change} placeholder="e.g. 13.8"/></label><label>Measurement unit<input maxLength="40" name="unit" value={v.unit} onChange={change} placeholder="e.g. g/dL"/></label><label className="span2">Reference range<input maxLength="100" name="reference_range" value={v.reference_range} onChange={change} placeholder="e.g. 12â€“16 g/dL (from your report)"/><small>Leave blank when no range is provided. We do not assume reference ranges.</small></label><label className="span2">Optional notes<textarea maxLength="1000" name="notes" value={v.notes} onChange={change} placeholder="Context you want to remember"/></label>{error&&<div className="error span2">{error}</div>}<div className="formactions span2"><button className="primary" disabled={busy}>{busy?<LoaderCircle className="spin"/>:<Plus size={16}/>} Save result</button></div></form>{saved&&<div className="saved"><CheckCircle2/> Result saved <Status status={saved.test_result.status}/></div>}<div className="disclaimer inline">{safe}</div></section></>}
function Reports({history=false}){const{data,error,loading,reload}=useData();const[query,Q]=useState('');async function del(id){if(!confirm('Delete this report and its test results?'))return;try{await api.delete(`/reports/${id}`);reload()}catch(e){alert(e.response?.data?.detail||'Could not delete report')}}const list=(data||[]).filter(x=>x.name.toLowerCase().includes(query.toLowerCase()));return <><PageTitle kicker={history?'TEST HISTORY':'YOUR LIBRARY'} title={history?'Test history':'My reports'} sub={history?'Review reports and analyses across your account.':'Your uploaded reports and their analysis status.'}/><section className="panel reportpanel"><div className="reporttoolbar"><div className="searchbox"><Search size={16}/><input placeholder="Search reportsâ€¦" value={query} onChange={e=>Q(e.target.value)}/></div><NavLink className="primary" to="/upload"><Plus size={16}/> Upload report</NavLink></div>{error&&<div className="error">{error}</div>}{loading?<Empty loading title="Loading reports" desc=""/>:list.length?<div className="reportlist">{list.map(r=><div className="reportrow" key={r.id}><div className="fileicon"><FileText/></div><div className="reportname"><b>{r.name}</b><span>{new Date(r.created_at).toLocaleString()} Â· {r.test_count||0} tests</span></div><Status status={r.status==='analyzed'?'normal':'not_available'}/><NavLink className="secondary compact" to={`/report/${r.id}`}>View</NavLink><button title="Delete report" className="iconbtn danger" onClick={()=>del(r.id)}><Trash2 size={17}/></button></div>)}</div>:<Empty title="No reports match" desc="Upload a report to start building your history."/>}</section></>}
function ReportDetail(){
  const{id}=useParams();
  const[record,R]=useState(null),[error,E]=useState(''),[ai,A]=useState(null),[explaining,setExplaining]=useState(false),[reanalyzing,RA]=useState(false),[comparison,CMP]=useState([]),[language,LANG]=useState("English");
  useEffect(()=>{
    api.get('/reports/'+id).then(x=>{
      R(x.data);
      if(x.data.explanations?.[0]){
        A({explanations:x.data.explanations[0].explanations,disclaimer:safe});
        LANG(x.data.explanations[0].language||"English");
      }
    }).catch(e=>E(e.response?.data?.detail||'Could not load report.'));
  },[id]);
  useEffect(()=>{api.get('/reports/'+id+'/comparison').then(x=>CMP(x.data.comparisons||[])).catch(()=>CMP([]))},[id]);
  async function download(path,fallback){
    try{
      const response=await api.get(path,{responseType:'blob'});
      const a=document.createElement('a');a.href=URL.createObjectURL(response.data);a.download=fallback;a.click();URL.revokeObjectURL(a.href);
    }catch(e){E(e.response?.data?.detail||'Download failed.')}
  }
  async function ask(){
    setExplaining(true);E('');
    try{A((await api.post('/explanations',{results:record.test_results,report_id:id,language})).data)}
    catch(e){E(e.response?.data?.detail||'Could not generate explanations.')}
    finally{setExplaining(false)}
  }
  async function reanalyze(){
    A(null);RA(true);E('');
    try{
      const{data}=await api.post('/reports/'+id+'/reanalyze');
      R({...record,report:{...record.report,test_count:data.test_count,status:data.status},test_results:data.test_results.map((r,i)=>({...r,id:'reanalyzed-'+i}))});
      if(!data.test_count)E(data.message);
    }catch(e){E(e.response?.data?.detail||'Could not re-analyze this report.')}
    finally{RA(false)}
  }
  if(error&&!record)return <div className="error">{error}</div>;
  if(!record)return <Empty loading title="Loading report" desc=""/>;
  return <>
    <PageTitle kicker="REPORT DETAILS" title={record.report.name} sub={'Added '+new Date(record.report.created_at).toLocaleString()}/>
    {error&&<div className="error">{error}</div>}
    <section className="panel results">
      <div className="panelhead">
        <div><h2>Test results</h2><p>Extracted values and supplied ranges</p></div>
        <div className="btnrow">
          {record.report.has_file&&<button className="secondary" onClick={()=>download('/reports/'+id+'/file',record.report.name+'.pdf')}><Download size={16}/> Original PDF</button>}
          <button className="secondary" onClick={()=>download('/reports/'+id+'/summary',record.report.name+'-summary.txt')}><Download size={16}/> Download summary</button>
          {record.report.has_file&&<button className="secondary" onClick={reanalyze} disabled={reanalyzing||explaining}>{reanalyzing?<LoaderCircle className="spin" size={16}/>:<Activity size={16}/>} Retry extraction</button>}
          {record.test_results.length>0&&<>
            <label className="language-select">Explanation language
              <select value={language} onChange={e=>LANG(e.target.value)}><option>English</option><option>Hindi</option><option>Odia</option></select>
            </label>
            <button className="primary" onClick={ask} disabled={explaining||reanalyzing}>{explaining?<><LoaderCircle className="spin" size={16}/> Explaining...</>:<><Brain size={16}/> Explain</>}</button>
          </>}
        </div>
      </div>
      <div className="comparison-block">
        <h3>Report comparison</h3>
        <p>Current values compared with the latest earlier matching test and unit.</p>
        {comparison.length===0?<p>No matching tests were found in earlier reports.</p>:<div className="tablewrap"><table><thead><tr><th>Test</th><th>Previous</th><th>Current</th><th>Change</th><th>Previous report</th></tr></thead><tbody>
          {comparison.map((item,i)=><tr key={i}><td>{item.test_name}</td><td>{item.previous_value} {item.unit}</td><td>{item.current_value} {item.unit}</td><td>{typeof item.current_value==="number"&&typeof item.previous_value==="number"?String(item.current_value-item.previous_value>0?"+":"")+(item.current_value-item.previous_value).toFixed(2)+' '+item.unit:"N/A"}</td><td>{item.previous_report_name} - {new Date(item.previous_report_date).toLocaleDateString()}</td></tr>)}
        </tbody></table></div>}
      </div>
      {record.test_results.length?<ResultTable rows={record.test_results}/>:<Empty loading={reanalyzing} title={reanalyzing?'Extracting test results':'No structured results found'} desc={reanalyzing?'':'Try extraction again or add the values manually.'}/>}
      {ai&&<div className="aioutput">{ai.explanations.map((x,i)=><div key={i}><h3>{x.test_name}</h3><p>{x.what_test_is}</p><p>{x.result_meaning}</p><p><b>Range:</b> {x.range_note}</p><p><b>General factors:</b> {x.general_factors}</p><b>Ask your doctor</b><ul>{x.doctor_questions?.map(q=><li key={q}>{q}</li>)}</ul></div>)}</div>}
      <div className="disclaimer inline">{safe}</div>
    </section>
  </>;
}
function Explainer(){return <><PageTitle kicker="LEARN" title="AI medical explainer" sub="Get plain language context for a result you already have."/><section className="panel explainpanel"><div className="explainhero"><div className="explainmark"><Brain size={25}/></div><div><h2>Understand the words on your report</h2><p>Open a saved report and choose <b>Explain</b> to receive an educational summary of its results.</p></div></div><div className="explainfeatures"><div><CheckCircle2/><b>Plain language</b><span>Definitions and context without unnecessary jargon.</span></div><div><Activity/><b>Report comparison</b><span>Compare current results with previous values when test names and units match.</span></div><div><Brain/><b>English, Hindi and Odia</b><span>Choose the language for each report explanation.</span></div><div><Shield/><b>Carefully bounded</b><span>No diagnosis, prescriptions, or treatment instructions.</span></div></div><NavLink to="/reports" className="primary">Browse my reports <ChevronRight size={16}/></NavLink><div className="disclaimer inline">{safe}</div></section></>}
function SettingsPage({user,update,security=false}){const[name,N]=useState(user.name||''),[email,EM]=useState(user.email||''),[password,P]=useState(''),[currentPass,CP]=useState(''),[newPass,NP]=useState(''),[error,E]=useState(''),[message,M]=useState('');async function save(e){e.preventDefault();E('');M('');try{const{data}=await api.put('/profile',{name});localStorage.setItem('user',JSON.stringify(data));update(data);M('Profile updated.')}catch(x){E(x.response?.data?.detail||'Could not update profile.')}}async function changePassword(e){e.preventDefault();E('');M('');try{await api.put('/profile/password',{current_password:currentPass,new_password:newPass});localStorage.clear();location.href='/login'}catch(x){E(x.response?.data?.detail||'Could not update password.')}}async function remove(e){e.preventDefault();E('');try{await api.delete('/account',{data:{password}});localStorage.clear();location.href='/login'}catch(x){E(x.response?.data?.detail||'Could not delete account.')}}return <><PageTitle kicker={security?'SECURITY':'PREFERENCES'} title={security?'Security settings':'Profile settings'} sub={security?'Manage account access and permanently remove your account.':'Update your account details.'}/>{!security&&<section className="panel formpanel settingscard"><div className="sectiontitle"><div className="settingsicon"><UserRound/></div><div><h2>Profile information</h2><p>Your name and sign-in email</p></div></div><form onSubmit={save} className="settingsform"><label>Full name<input required maxLength="100" value={name} onChange={e=>N(e.target.value)}/></label><label>Email address<input disabled value={email}/><small>Contact support to change your sign-in email.</small></label>{error&&<div className="error">{error}</div>}{message&&<div className="success">{message}</div>}<button className="primary">Save changes</button></form></section>}{security&&<><section className="panel settingscard"><div className="sectiontitle"><div className="settingsicon"><LockKeyhole/></div><div><h2>Account security</h2><p>Private routes require your signed-in bearer token.</p></div></div><p className="securitycopy">Sign out from shared devices when you are finished. Deleting your account permanently removes your profile, reports, test results, and saved explanations.</p><form onSubmit={changePassword} className="settingsform"><label>Current password<input type="password" required autoComplete="current-password" value={currentPass} onChange={e=>CP(e.target.value)}/></label><label>New password<input type="password" required minLength="10" autoComplete="new-password" value={newPass} onChange={e=>NP(e.target.value)}/></label><button className="primary">Change password</button></form></section><section className="panel dangerzone"><div className="sectiontitle"><div className="settingsicon red"><Trash2/></div><div><h2>Delete account</h2><p>This action cannot be undone.</p></div></div><form onSubmit={remove} className="settingsform"><label>Confirm your password<input type="password" required value={password} onChange={e=>P(e.target.value)} placeholder="Your current password"/></label>{error&&<div className="error">{error}</div>}<button className="dangerbutton"><Trash2 size={16}/> Permanently delete account</button></form></section></>}</>}
function PageTitle({kicker,title,sub}){return <div className="pagetitle"><div className="eyebrow">{kicker}</div><h1>{title}</h1><p>{sub}</p></div>}

export default App;

