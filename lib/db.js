import { neon } from "@neondatabase/serverless";
import crypto from "node:crypto";
import { cookies } from "next/headers";

export const sql = neon(process.env.DATABASE_URL);
export const inr = (n) => "₹" + Number(n).toLocaleString("en-IN");

export function hashPw(pw) {
  const salt = crypto.randomBytes(16).toString("hex");
  const h = crypto.scryptSync(pw, salt, 64).toString("hex");
  return salt + ":" + h;
}
export function verifyPw(pw, stored) {
  try {
    const [salt, h] = stored.split(":");
    const cand = crypto.scryptSync(pw, salt, 64).toString("hex");
    return crypto.timingSafeEqual(Buffer.from(h), Buffer.from(cand));
  } catch { return false; }
}
export async function currentUser() {
  const c = await cookies();
  const token = c.get("refone_session")?.value;
  if (!token) return null;
  const rows = await sql`SELECT u.id,u.name,u.email,u.role FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token=${token} AND s.expires_at>now()`;
  return rows[0] || null;
}
export async function requireUser(next = "/login") {
  const u = await currentUser();
  if (!u) { const { redirect } = await import("next/navigation"); redirect(next.startsWith("/login") ? next : "/login?next=" + encodeURIComponent(next)); }
  return u;
}
export async function requireAdmin() {
  const u = await currentUser();
  if (!u) { const { redirect } = await import("next/navigation"); redirect("/login?next=/admin"); }
  if (u.role !== "admin") { const { redirect } = await import("next/navigation"); redirect("/?denied=admin"); }
  return u;
}
export function explainCondition(l) {
  const gradeLine = { A: "Grade A — looks almost new: no visible scratches on screen or body in normal use.", B: "Grade B — lightly used: light marks may be visible if you look closely, but nothing that affects use.", C: "Grade C — well used: visible scratches/dents expected; fully checked and working, best value." }[l.grade] || "";
  const batt = l.battery_health >= 90 ? `Battery at ${l.battery_health}% health — expect a full day of normal use, minimal charging worries.`
    : l.battery_health >= 80 ? `Battery at ${l.battery_health}% health — comfortable for a day of calls, social media and photos; carry a charger for heavy travel days.`
    : `Battery at ${l.battery_health}% health — will need charging sooner (roughly 60–75% of a new phone's day); fine if you charge nightly or carry a power bank.`;
  const notesLine = l.notes ? `Inspector's note for this exact phone: ${l.notes}. Covered by ${l.warranty_months}-month warranty.` : `This exact ${l.colour} unit passed all 40 checks. Covered by ${l.warranty_months}-month warranty.`;
  return [gradeLine, batt, notesLine];
}
