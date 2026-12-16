import { sql, currentUser } from "../../../lib/db";
export async function POST(req){ const u=await currentUser(); if(!u) return Response.redirect(new URL("/login?next=/orders",req.url),303);
const fd=await req.formData(); const oid=Number(fd.get("order_id")), reason=(fd.get("reason")||"").trim();
const o=await sql`SELECT * FROM orders WHERE id=${oid} AND user_id=${u.id}`;
if(!o[0]) return Response.redirect(new URL("/orders",req.url),303);
if(!o[0].delivered_at || (Date.now()-new Date(o[0].delivered_at).getTime())>7*864e5) return Response.redirect(new URL(`/orders/${oid}?err=${encodeURIComponent("Return window is 7 days from delivery — this order is outside it.")}`,req.url),303);
await sql`INSERT INTO returns(order_id,user_id,reason,status) VALUES(${oid},${u.id},${reason},'requested')`;
return Response.redirect(new URL(`/orders/${oid}`,req.url),303); }
