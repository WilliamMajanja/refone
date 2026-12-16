import { sql, currentUser } from "../../../../lib/db";
export async function POST(req){ const u=await currentUser(); if(!u||u.role!=="admin") return Response.redirect(new URL("/?denied=admin",req.url),303);
const fd=await req.formData(); await sql`UPDATE returns SET status=${fd.get("status")} WHERE id=${Number(fd.get("id"))} AND status='requested'`;
return Response.redirect(new URL("/admin?ok="+encodeURIComponent("Return "+fd.get("status")+"."),req.url),303); }
