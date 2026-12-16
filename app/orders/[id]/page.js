import { sql, inr, requireUser } from "../../../lib/db";
import { notFound } from "next/navigation";
export const dynamic="force-dynamic";
export default async function Page({params,searchParams}){ const u=await requireUser("/orders"); const {id}=await params; const sp=await searchParams;
const r=await sql`SELECT * FROM orders WHERE id=${id} AND user_id=${u.id}`; // IDOR-safe: other users' orders look like they don't exist
if(!r[0]) notFound(); const o=r[0];
const items=await sql`SELECT l.*,oi.price FROM order_items oi JOIN listings l ON l.id=oi.listing_id WHERE oi.order_id=${o.id}`;
const rets=await sql`SELECT * FROM returns WHERE order_id=${o.id} ORDER BY created_at DESC`;
const within7 = o.delivered_at && (Date.now()-new Date(o.delivered_at).getTime()) <= 7*24*3600*1000 && (Date.now()-new Date(o.delivered_at).getTime())>=-0;
const canReturn = o.delivered_at ? (new Date(o.delivered_at) <= new Date(Date.now()+86400000) && (Date.now()-new Date(o.delivered_at).getTime())<=7*864e5) : false;
return(<><a href="/orders">← All orders</a><h1>Order #{o.id}</h1>
{sp.ok&&<div className="ok">🎉 Order placed with fake payment. Your phone(s) are now marked SOLD and gone from the store.</div>}
{sp.err&&<div className="err">{sp.err}</div>}
<div className="panel"><p><b>{inr(o.total)}</b> · {o.payment_status} · Ordered {new Date(o.created_at).toLocaleString("en-IN")}<br/>
Deliver to: {o.name}, {o.address}, {o.city} {o.pincode}<br/>Delivery date: {o.delivered_at?new Date(o.delivered_at).toLocaleDateString("en-IN"):"—"}</p>
{items.map(l=><p key={l.id}>📱 {l.brand} {l.model} — Grade {l.grade}, {l.battery_health}% battery, {l.colour}, {l.storage_gb}GB — {inr(l.price)} <span className="tag red">sold</span></p>)}</div>
<div className="panel"><h3>Returns (within 7 days of delivery)</h3>
{rets[0]?rets.map(x=><p key={x.id}>Return #{x.id}: “{x.reason}” — <b>{x.status}</b></p>):<p className="muted">No return requested yet.</p>}
{canReturn ? <form className="stack" action="/api/returns" method="post"><input type="hidden" name="order_id" value={o.id}/>
<div><label>Reason for return</label><input name="reason" required placeholder="e.g. Battery drains too fast"/></div><button type="submit">Request return</button></form>
: <p className="small muted">Returns open for 7 days after delivery{ o.delivered_at?` (yours: ${new Date(o.delivered_at).toLocaleDateString("en-IN")})`:""}. This window has closed or not started safely.</p>}
</div></>)}
