import React,{useState} from "react";
const base=import.meta.env.VITE_ANALYTICS_API_URL || "/analytics";
export default function FinSightAnalyst(){
 const [key,setKey]=useState(""),[question,setQuestion]=useState(""),[result,setResult]=useState(null),[error,setError]=useState("");
 async function request(path,body){
  setError("");
  try{
   const r=await fetch(base+path,{method:body?"POST":"GET",headers:{"X-Analytics-Key":key,"Content-Type":"application/json"},body:body?JSON.stringify(body):undefined});
   if(!r.ok)throw Error("HTTP "+r.status);
   setResult(await r.json());
  }catch(e){setError(e.message)}
 }
 return <main><h1>FinSight AI Analyst</h1><p>Synthetic financial data only</p><label>API key <input type="password" value={key} onChange={e=>setKey(e.target.value)}/></label>
 {["summary","monthly","regions","quality"].map(n=><button key={n} onClick={()=>request("/metrics/"+n)}>{n}</button>)}
 <label>Question <input value={question} onChange={e=>setQuestion(e.target.value)}/></label><button onClick={()=>request("/ask",{question})}>Ask</button><p role="alert">{error}</p><pre>{result?JSON.stringify(result,null,2):""}</pre></main>
}
