"use client";
import {useEffect,useState} from "react";

async function review(action, body={}) {
  const response = await fetch("/api/review",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({action,...body})});
  const result = await response.json();
  if (!response.ok) throw new Error(result.detail || "Request failed");
  return result;
}

export default function Page() {
  const [samples,setSamples]=useState({});
  const [sample,setSample]=useState("filter");
  const [draft,setDraft]=useState(null);
  const [status,setStatus]=useState("Loading samples...");
  const [busy,setBusy]=useState(false);
  useEffect(()=>{review("samples").then(items=>{setSamples(items);setStatus("Ready to generate.");}).catch(error=>setStatus(error.message));},[]);
  async function generate(saved) {
    setBusy(true);setDraft(null);setStatus("Generating...");
    try {
      const result=await review("generate",{sample,saved});
      setDraft(result);
      const notice={live:"",saved:"Saved model draft. ",quota:"Live quota reached. Showing a saved model draft. ",unavailable:"Live inference unavailable. Showing a saved model draft. "}[result.source];
      setStatus(notice+(result.passed ? "Passed: found exact part number " : "Blocked: missing or changed part number ")+result.part+".");
    } catch(error){setStatus(error.message);} finally{setBusy(false);}
  }
  async function approve() {
    setBusy(true);
    try {await review("approve",{token:draft.token});setDraft({...draft,approved:true});setStatus("Approved for this page session.");}
    catch(error){setStatus(error.message);} finally{setBusy(false);}
  }
  return <main>
    <h1>Groundwork demo</h1><p>Generate appliance catalog copy and verify the exact part number before approval.</p>
    <label>Sample product <select value={sample} disabled={busy} onChange={event=>{setSample(event.target.value);setDraft(null);setStatus("Ready to generate.");}}>
      {Object.entries(samples).map(([key,value])=><option key={key} value={key}>{value.title}</option>)}
    </select></label>
    <h2>Source record</h2><pre style={{whiteSpace:"pre-wrap"}}>{JSON.stringify(samples[sample],null,2)}</pre>
    <button disabled={busy||!samples[sample]} onClick={()=>generate(false)}>Generate description</button>{" "}
    <button disabled={busy||!samples[sample]} onClick={()=>generate(true)}>Use saved draft</button>
    <h2>Draft</h2><p>{draft?.draft||"No draft yet."}</p>
    <p role="status">{status}</p>
    <button disabled={busy||!draft?.passed||draft.approved} onClick={approve}>Approve draft</button>
  </main>;
}
