import { sql, hashPw, verifyPw } from "../../../lib/db";
import { cookies } from "next/headers";
import crypto from "node:crypto";
export async function POST(req) {
  const fd = await req.formData(); const mode = fd.get("mode");
  const name = (fd.get("name")||"").trim(), email = (fd.get("email")||"").trim().toLowerCase(), pw = fd.get("password")||"", next = fd.get("next")||"/";
  const fail = (m) => { const u = new URL(req.url); u.pathname = mode==="signup"?"/signup":"/login"; u.searchParams.set("err",m); if(next&&next!=="/")u.searchParams.set("next",next); return Response.redirect(u,303); };
  if (!email.includes("@") || pw.length < 6) return fail("Enter a valid email and a password of at least 6 characters.");
  let user;
  if (mode === "signup") {
    if (!name) return fail("Please enter your name.");
    const ex = await sql`SELECT id FROM users WHERE email=${email}`; if (ex[0]) return fail("An account with this email already exists. Please log in.");
    const r = await sql`INSERT INTO users(name,email,pw_hash,role) VALUES(${name},${email},${hashPw(pw)},'user') RETURNING id,name,email,role`; user = r[0];
  } else {
    const r = await sql`SELECT * FROM users WHERE email=${email}`;
    if (!r[0] || !verifyPw(pw, r[0].pw_hash)) return fail("Wrong email or password.");
    user = r[0];
  }
  const token = crypto.randomBytes(32).toString("hex");
  await sql`INSERT INTO sessions(token,user_id,expires_at) VALUES(${token},${user.id},now()+interval '7 days')`;
  const c = await cookies(); c.set("refone_session", token, { httpOnly:true, sameSite:"lax", path:"/", maxAge:60*60*24*7, secure: new URL(req.url).protocol==="https:" });
  const dest = (next && next.startsWith("/") && !next.startsWith("//")) ? next : "/";
  return Response.redirect(new URL(dest, req.url), 303);
}
