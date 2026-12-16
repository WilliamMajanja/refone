import { sql, inr, currentUser } from "../../lib/db";
export const dynamic="force-dynamic";
export default async function Page({searchParams}){ const sp=await searchParams; const u=await currentUser();
const quotes=await sql`SELECT * FROM quote_table ORDER BY model,condition`;
let quote=null;
if(sp.model&&sp.condition){ const q=quotes.find(x=>x.model===sp.model&&x.condition===sp.condition); quote=q?q.price:null; }
return(<><h1>Sell your phone to ReFone</h1>
<div className="panel"><p>Pick your model and condition — you get a <b>fixed quote</b> from the price table our admin maintains. No haggling, no surprises.</p>
<form className="stack" method="get">
<div><label>Model (from our quote table)</label><select name="model" defaultValue={sp.model||""} required><option value="" disabled>Choose…</option>{[...new Set(quotes.map(q=>q.model))].map(m=><option key={m}>{m}</option>)}</select></div>
<div><label>Condition</label><select name="condition" defaultValue={sp.condition||""} required><option value="" disabled>Choose…</option><option>Like new</option><option>Good</option><option>Fair</option><option>Damaged screen</option></select></div>
<button type="submit">Get my fixed quote</button></form>
{sp.model&&quote!==null&&<div className="ok">Your fixed quote for {sp.model} ({sp.condition}): <b>{inr(quote)}</b></div>}
{sp.model&&quote===null&&<div className="err">No quote row for that combo yet — admin may need to add it in Admin → Quote table.</div>}
{quote!==null&&<form className="stack" action="/api/sell" method="post" style={{marginTop:12}}><input type="hidden" name="model" value={sp.model}/><input type="hidden" name="condition" value={sp.condition}/><input type="hidden" name="quote" value={quote}/>
<div><label>Your phone details / notes</label><input name="notes" placeholder="e.g. Battery 88%, no scratches, with box"/></div>
<button type="submit">{u?"Submit sell request at this quote":"Log in to submit (you'll be sent to login)"}</button></form>}
{sp.ok&&<div className="ok">✅ Sell request saved at the fixed quote. We’ll contact you to arrange pickup.</div>}
</div>
<div className="panel"><h3>Current fixed quote table (set by admin)</h3>
<table><thead><tr><th>Model</th><th>Condition</th><th>Quote</th></tr></thead><tbody>{quotes.map(q=><tr key={q.id}><td>{q.model}</td><td>{q.condition}</td><td>{inr(q.price)}</td></tr>)}</tbody></table></div></>)}
