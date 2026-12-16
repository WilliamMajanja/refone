import { sql } from "../../../../lib/db";
import { cookies } from "next/headers";
export async function POST(req){ const c=await cookies(); const t=c.get("refone_session")?.value; if(t) await sql`DELETE FROM sessions WHERE token=${t}`; c.delete("refone_session"); return Response.redirect(new URL("/",req.url),303); }
