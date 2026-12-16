import { sql, currentUser } from "../../../../lib/db";
export async function POST(req){
  const u = await currentUser();
  if(!u) return Response.redirect(new URL("/login?next=/cart",req.url),303);
  const fd = await req.formData(); const id = Number(fd.get("listing_id"));
  const r = await sql`SELECT * FROM listings WHERE id=${id} AND status='available'`;
  if(!r[0]) return Response.redirect(new URL(`/product/${id}?msg=${encodeURIComponent("Sorry — this phone is no longer available (sold).")}`,req.url),303);
  await sql`INSERT INTO cart_items(user_id,listing_id) VALUES(${u.id},${id}) ON CONFLICT (user_id,listing_id) DO NOTHING`;
  return Response.redirect(new URL("/cart",req.url),303);
}
