import React,{useState} from "react";
export default function Analyst(){
 const [key,setKey]=useState(""),[data,setData]=useState({}),[question,setQuestion]=useState(""),[answer,setAnswer]=useState(null),[error,setError]=useState("");
 async function request(path,body){const r=await fetch(path,{method:body?"POST":"GET",headers:{"X-Analytics-Key":key,"Content-Type":"application/json"},body:body?JSON.stringify(body):undefined});if(!r.ok)throw Error("HTTP "+r.status);return r.json()}
 async function load(){try{setError("");const entries=await Promise.all(["summary","monthly","regions","quality"].map(async n=>[n,(await request("/metrics/"+n)).rows]));setData(Object.fromEntries(entries))}catch(e){setError(e.message)}}
 function table(rows){const keys=Object.keys(rows?.[0]||{});return <table><thead><tr>{keys.map(k=><th key={k}>{k}</th>)}</tr></thead><tbody>{rows?.map((r,i)=><tr key={i}>{keys.map(k=><td key={k}>{String(r[k]??"")}</td>)}</tr>)}</tbody></table>}
 return <main><h1>FinSight Analyst</h1><p>Synthetic data only</p><input aria-label="API key" type="password" value={key} onChange={e=>setKey(e.target.value)}/><button onClick={load}>Load metrics</button><p role="alert">{error}</p>{Object.entries(data).map(([n,rows])=><section key={n}><h2>{n}</h2>{table(rows)}</section>)}<input aria-label="Question" value={question} onChange={e=>setQuestion(e.target.value)}/><button onClick={async()=>{try{setAnswer(await request("/ask",{question}))}catch(e){setError(e.message)}}}>Ask</button>{answer?.rows?table(answer.rows):answer?.answer}</main>
}
