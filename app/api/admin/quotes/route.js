import { sql, currentUser } from "../../../../lib/db";
export async function POST(req){ const u=await currentUser(); if(!u||u.role!=="admin") return Response.redirect(new URL("/?denied=admin",req.url),303);
const fd=await req.formData();
if(fd.get("id")) await sql`UPDATE quote_table SET price=${Number(fd.get("price"))} WHERE id=${Number(fd.get("id"))}`;
else await sql`INSERT INTO quote_table(model,condition,price) VALUES(${fd.get("model")},${fd.get("condition")},${Number(fd.get("price"))}) ON CONFLICT(model,condition) DO UPDATE SET price=EXCLUDED.price`;
return Response.redirect(new URL("/admin?ok="+encodeURIComponent("Quote table updated."),req.url),303); }
