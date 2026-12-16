import { sql, inr, requireUser } from "../../lib/db";
export const dynamic="force-dynamic";
export default async function Page({searchParams}){ const u=await requireUser("/cart"); const sp=await searchParams;
const items=await sql`SELECT l.* FROM cart_items c JOIN listings l ON l.id=c.listing_id WHERE c.user_id=${u.id} ORDER BY c.added_at DESC`;
const total=items.reduce((s,l)=>s+Number(l.price),0);
return(<><h1>Your cart</h1>{sp.msg&&<div className="err">{sp.msg}</div>}
{items.length===0?<div className="panel">Your cart is empty. <a href="/">Browse unique phones →</a></div>:<>
<div className="panel">{items.map(l=><div key={l.id} className="flex" style={{justifyContent:"space-between",borderBottom:"1px solid #eee",padding:"10px 0"}}>
<span><b>{l.brand} {l.model}</b> <span className="muted">Grade {l.grade} · {l.battery_health}% · {l.storage_gb}GB · {l.colour}</span></span><span>{inr(l.price)}</span>
<form action="/api/cart/remove" method="post"><input type="hidden" name="listing_id" value={l.id}/><button className="danger" type="submit">Remove</button></form></div>)}
<p><b>Total: {inr(total)}</b> <span className="small muted">(each phone is quantity 1 — it exists only once)</span></p>
<a className="btn" href="/checkout">Go to checkout →</a></div></>}
<p className="small muted">Cart rows live in the <code>cart_items</code> table, keyed by your user id — log in on another device and it's still here.</p></>)}
