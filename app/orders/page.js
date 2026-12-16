import { sql, inr, requireUser } from "../../lib/db";
export const dynamic="force-dynamic";
export default async function Page(){ const u=await requireUser("/orders");
const orders=await sql`SELECT o.*, (SELECT string_agg(l.brand||' '||l.model||' (Grade '||l.grade||')',', ') FROM order_items oi JOIN listings l ON l.id=oi.listing_id WHERE oi.order_id=o.id) items FROM orders o WHERE o.user_id=${u.id} ORDER BY o.created_at DESC`;
return(<><h1>My orders</h1>
{orders.length===0?<div className="panel">No orders yet. <a href="/">Find your phone →</a></div>:
orders.map(o=><div className="panel" key={o.id}><b>Order #{o.id}</b> · {new Date(o.created_at).toLocaleDateString("en-IN")} · {o.items} · <b>{inr(o.total)}</b> · {o.payment_status}
<br/><span className="small muted">Delivered: {o.delivered_at?new Date(o.delivered_at).toLocaleDateString("en-IN"):"—"} · {o.city} {o.pincode}</span>
<br/><a href={`/orders/${o.id}`}>View order & returns →</a></div>)}
<p className="small muted">Orders are filtered by your user id in SQL — changing an order number in the URL cannot show someone else's order (try it).</p></>)}
