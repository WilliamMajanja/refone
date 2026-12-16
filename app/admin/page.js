import { sql, inr, requireAdmin } from "../../lib/db";
export const dynamic="force-dynamic";
export default async function Page({searchParams}){ const u=await requireAdmin(); const sp=await searchParams;
const listings=await sql`SELECT * FROM listings ORDER BY status,created_at DESC`;
const orders=await sql`SELECT o.*,u.email buyer,(SELECT string_agg(l.brand||' '||l.model,', ') FROM order_items oi JOIN listings l ON l.id=oi.listing_id WHERE oi.order_id=o.id) items FROM orders o JOIN users u ON u.id=o.user_id ORDER BY o.created_at DESC`;
const rets=await sql`SELECT r.*,u.email FROM returns r JOIN users u ON u.id=r.user_id ORDER BY r.created_at DESC`;
const sells=await sql`SELECT s.*,u.email FROM sell_requests s JOIN users u ON u.id=s.user_id ORDER BY s.created_at DESC`;
const quotes=await sql`SELECT * FROM quote_table ORDER BY model,condition`;
const country=(arr)=>`<option value="">`;
return(<><h1>Admin — ReFone control room</h1>
<p className="muted">Logged in as {u.email} (role: admin, checked on the server for this page and every action below). Typing /admin as a normal user redirects away.</p>
{sp.ok&&<div className="ok">{sp.ok}</div>}
<div className="panel"><h2>Add a new unique listing</h2>
<form className="stack" action="/api/admin/listings" method="post">
<div className="flex"><div><label>Brand</label><input name="brand" required placeholder="Apple"/></div><div><label>Model</label><input name="model" required placeholder="iPhone 12"/></div></div>
<div className="flex"><div><label>Grade</label><select name="grade"><option>A</option><option>B</option><option>C</option></select></div>
<div><label>Battery %</label><input name="battery_health" type="number" min="50" max="100" required defaultValue="88"/></div>
<div><label>Storage GB</label><input name="storage_gb" type="number" required defaultValue="128"/></div>
<div><label>Colour</label><input name="colour" required defaultValue="Black"/></div></div>
<div className="flex"><div><label>Warranty months</label><input name="warranty_months" type="number" required defaultValue="6"/></div>
<div><label>Price ₹</label><input name="price" type="number" required min="1"/></div></div>
<div><label>Image URL</label><input name="image_url" defaultValue="https://images.unsplash.com/photo-1511707171634-5f897ff02aa9?w=900"/></div>
<div><label>Inspector notes</label><input name="notes" placeholder="Light scratch on frame…"/></div>
<button type="submit">Add listing (stock = 1)</button></form></div>

<div className="panel"><h2>All listings ({listings.length})</h2><div style={{overflowX:"auto"}}><table><thead><tr><th>Phone</th><th>Grade/Batt</th><th>Price</th><th>Status</th><th>Edit price/grade</th></tr></thead><tbody>
{listings.map(l=><tr key={l.id}><td>{l.brand} {l.model}<br/><span className="small muted">{l.storage_gb}GB · {l.colour} · {l.warranty_months}mo</span></td><td>{l.grade} / {l.battery_health}%</td><td>{inr(l.price)}</td><td>{l.status}</td>
<td>{l.status==="available"?<form action="/api/admin/listings" method="post" className="flex"><input type="hidden" name="id" value={l.id}/><input name="price" type="number" defaultValue={l.price} style={{width:90}}/><select name="grade" defaultValue={l.grade}><option>A</option><option>B</option><option>C</option></select><button className="secondary" type="submit">Save</button></form>:"—"}</td></tr>)}
</tbody></table></div></div>

<div className="panel"><h2>All orders ({orders.length})</h2>{orders.length===0?<p className="muted">None yet.</p>:<table><thead><tr><th>#</th><th>Buyer</th><th>Items</th><th>Total</th><th>When</th></tr></thead><tbody>
{orders.map(o=><tr key={o.id}><td><a href={`/orders/${o.id}`}>{o.id}</a></td><td>{o.buyer}</td><td>{o.items}</td><td>{inr(o.total)}</td><td>{new Date(o.created_at).toLocaleDateString("en-IN")}</td></tr>)}</tbody></table>}</div>

<div className="panel"><h2>Return requests</h2>{rets.length===0?<p className="muted">None.</p>:rets.map(r=><div key={r.id} className="flex" style={{justifyContent:"space-between"}}><span>Order #{r.order_id} by {r.email}: “{r.reason}” — <b>{r.status}</b></span>
{r.status==="requested"&&<span className="flex"><form action="/api/admin/returns" method="post"><input type="hidden" name="id" value={r.id}/><input type="hidden" name="status" value="approved"/><button type="submit">Approve</button></form>
<form action="/api/admin/returns" method="post"><input type="hidden" name="id" value={r.id}/><input type="hidden" name="status" value="rejected"/><button className="danger" type="submit">Reject</button></form></span>}</div>)}</div>

<div className="panel"><h2>Sell-your-phone requests</h2>{sells.length===0?<p className="muted">None yet.</p>:<table><thead><tr><th>Buyer</th><th>Model</th><th>Condition</th><th>Fixed quote</th><th>Notes</th></tr></thead><tbody>
{sells.map(s=><tr key={s.id}><td>{s.email}</td><td>{s.model}</td><td>{s.condition}</td><td>{inr(s.quote)}</td><td>{s.notes}</td></tr>)}</tbody></table>}</div>

<div className="panel"><h2>Quote table (fixed prices for “Sell your phone”)</h2>
<table><thead><tr><th>Model</th><th>Condition</th><th>Quote ₹</th><th></th></tr></thead><tbody>
{quotes.map(q=><tr key={q.id}><td>{q.model}</td><td>{q.condition}</td><td><form action="/api/admin/quotes" method="post" className="flex"><input type="hidden" name="id" value={q.id}/><input name="price" type="number" defaultValue={q.price} style={{width:110}}/><button className="secondary" type="submit">Update</button></form></td><td></td></tr>)}
</tbody></table>
<form action="/api/admin/quotes" method="post" className="flex" style={{marginTop:12}}><input name="model" required placeholder="Model e.g. iPhone 12" style={{maxWidth:200}}/>
<select name="condition" style={{maxWidth:180}}><option>Like new</option><option>Good</option><option>Fair</option><option>Damaged screen</option></select>
<input name="price" type="number" required placeholder="Quote ₹" style={{maxWidth:140}}/><button type="submit">Add quote row</button></form></div>
</>)}
