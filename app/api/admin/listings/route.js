import { sql, currentUser } from "../../../../lib/db";
export async function POST(req){ const u=await currentUser();
if(!u||u.role!=="admin") return Response.redirect(new URL("/?denied=admin",req.url),303);
const fd=await req.formData();
if(fd.get("id")){ await sql`UPDATE listings SET price=${Number(fd.get("price"))}, grade=${fd.get("grade")} WHERE id=${Number(fd.get("id"))} AND status='available'`; }
else{ await sql`INSERT INTO listings(brand,model,grade,battery_health,storage_gb,colour,warranty_months,price,image_url,notes,status) VALUES(${fd.get("brand")},${fd.get("model")},${fd.get("grade")},${Number(fd.get("battery_health"))},${Number(fd.get("storage_gb"))},${fd.get("colour")},${Number(fd.get("warranty_months"))},${Number(fd.get("price"))},${fd.get("image_url")||"https://images.unsplash.com/photo-1511707171634-5f897ff02aa9?w=900"},${fd.get("notes")||""},'available')`; }
return Response.redirect(new URL("/admin?ok="+encodeURIComponent("Listing saved — it now appears on the store."),req.url),303); }
