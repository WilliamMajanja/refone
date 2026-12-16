import { sql, inr } from "../../lib/db";
export const dynamic="force-dynamic";
export default async function Page({searchParams}){ const sp=await searchParams;
const ids=(sp.ids||"").split(",").map(x=>Number(x)).filter(Boolean).slice(0,3);
const all=await sql`SELECT * FROM listings WHERE status='available' ORDER BY brand,model`;
const sel=ids.map(id=>all.find(l=>l.id===id)).filter(Boolean);
const row=(label,fn)=> <tr><th>{label}</th>{sel.map(l=><td key={l.id}>{fn(l)}</td>)}</tr>;
return(<><h1>Compare up to 3 phones</h1>
<form className="panel" method="get"><label>Pick phones (Ctrl/Cmd-click for up to 3)</label>
<select name="ids" multiple size={10} defaultValue={ids.map(String)} style={{width:"100%"}}>{all.map(l=><option key={l.id} value={l.id}>{l.brand} {l.model} · Grade {l.grade} · {l.battery_health}% · {inr(l.price)}</option>)}</select>
<p className="small muted">Tip: on a product page click “Compare this phone”, then add more here. Max 3 shown.</p><button type="submit">Compare side by side</button></form>
{sel.length>0&&<div style={{overflowX:"auto"}}><table><thead><tr><th></th>{sel.map(l=><th key={l.id}><img src={l.image_url} alt="" style={{width:"100%",maxWidth:220,height:130,objectFit:"cover",borderRadius:10}}/><br/>{l.brand} {l.model}</th>)}</tr></thead><tbody>
{row("Price",l=>inr(l.price))}{row("Grade",l=>l.grade)}{row("Battery health",l=>l.battery_health+"%")}{row("Storage",l=>l.storage_gb+" GB")}{row("Colour",l=>l.colour)}{row("Warranty",l=>l.warranty_months+" months")}{row("",l=><a className="btn" href={`/product/${l.id}`}>View / buy</a>)}
</tbody></table></div>}
{sel.length===0&&<div className="panel">Pick at least one phone above.</div>}</>)}
