import { sql, currentUser } from "../../../../lib/db";
export async function POST(req){ const u=await currentUser(); if(!u) return Response.redirect(new URL("/login?next=/cart",req.url),303);
const fd=await req.formData(); await sql`DELETE FROM cart_items WHERE user_id=${u.id} AND listing_id=${Number(fd.get("listing_id"))}`;
return Response.redirect(new URL("/cart",req.url),303); }
