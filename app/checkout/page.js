import { sql, inr, requireUser } from "../../lib/db";
import GeoForm from "./GeoForm";
export const dynamic="force-dynamic";
export default async function Page({searchParams}){ const u=await requireUser("/checkout"); const sp=await searchParams;
const items=await sql`SELECT l.* FROM cart_items c JOIN listings l ON l.id=c.listing_id WHERE c.user_id=${u.id}`;
const total=items.reduce((s,l)=>s+Number(l.price),0);
return(<><h1>Checkout</h1>{sp.err&&<div className="err">{sp.err}</div>}
{items.length===0?<div className="panel">Your cart is empty — checkout with an empty cart is blocked. <a href="/">Go shopping →</a></div>:<>
<div className="two"><div className="panel"><h3>Delivery address</h3>
<GeoForm total={total} items={items}/></div>
<div className="panel"><h3>Your unique phones</h3>{items.map(l=><p key={l.id}>{l.brand} {l.model} (Grade {l.grade}) — <b>{inr(l.price)}</b></p>)}
<p><b>Total {inr(total)}</b></p><p className="small muted">Fake payment demo — no real money moves. Card fields are for show; type anything or leave the demo number.</p></div></div></>}
</>)}
