import { sql, currentUser } from "../../../lib/db";
export async function POST(req){
  const u=await currentUser();
  if(!u) return Response.redirect(new URL("/login?next=/checkout",req.url),303);
  const fd=await req.formData();
  const address=(fd.get("address")||"").trim(), city=(fd.get("city")||"").trim(), pincode=(fd.get("pincode")||"").trim(), name=(fd.get("name")||"").trim();
  const fail=(m)=>Response.redirect(new URL(`/checkout?err=${encodeURIComponent(m)}`,req.url),303);
  if(!address||!city||!/^\d{4,6}$/.test(pincode)) return fail("Please give a full address with city and a valid pincode.");
  const items=await sql`SELECT l.* FROM cart_items c JOIN listings l ON l.id=c.listing_id WHERE c.user_id=${u.id}`;
  if(items.length===0) return fail("Checkout with an empty cart is blocked — add a phone first.");
  const total=items.reduce((s,l)=>s+Number(l.price),0);
  // Atomic claim per phone: UPDATE ... WHERE status='available' only succeeds for ONE buyer race-wide.
  // If any phone was already sold, revert the ones we claimed in this attempt (rollback).
  const claimed=[];
  try{
    for(const l of items){
      const upd=await sql`UPDATE listings SET status='sold' WHERE id=${l.id} AND status='available' RETURNING id`;
      if(!upd[0]) throw new Error(`"${l.brand} ${l.model}" was just bought by someone else. It has been removed from your cart.`);
      claimed.push(l);
    }
    const o=await sql`INSERT INTO orders(user_id,total,name,address,city,pincode,payment_status,created_at,delivered_at) VALUES(${u.id},${total},${name},${address},${city},${pincode},'paid (fake)',now(),now()+interval '2 days') RETURNING id`;
    for(const l of claimed) await sql`INSERT INTO order_items(order_id,listing_id,price) VALUES(${o[0].id},${l.id},${l.price})`;
    await sql`DELETE FROM cart_items WHERE user_id=${u.id}`;
    return Response.redirect(new URL(`/orders/${o[0].id}?ok=1`,req.url),303);
  }catch(e){
    for(const l of claimed) await sql`UPDATE listings SET status='available' WHERE id=${l.id} AND status='sold' AND id NOT IN (SELECT listing_id FROM order_items)`;
    for(const l of items){ const r=await sql`SELECT status FROM listings WHERE id=${l.id}`; if(r[0]?.status!=="available") await sql`DELETE FROM cart_items WHERE user_id=${u.id} AND listing_id=${l.id}`; }
    return fail(e.message||"Checkout failed — a phone in your cart was just sold.");
  }
}
