import { sql, currentUser } from "../../../lib/db";
export async function POST(req){ const u=await currentUser(); if(!u) return Response.redirect(new URL("/login?next=/sell",req.url),303);
const fd=await req.formData();
await sql`INSERT INTO sell_requests(user_id,model,condition,quote,notes) VALUES(${u.id},${fd.get("model")},${fd.get("condition")},${Number(fd.get("quote"))},${fd.get("notes")||""})`;
return Response.redirect(new URL("/sell?ok=1",req.url),303); }
