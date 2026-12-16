import "./globals.css";
import { currentUser, sql } from "../lib/db";
export const metadata = { title: "ReFone — Checked refurbished phones, each one unique", description: "Grade A/B/C refurbished phones with battery health, warranty and 40-point checks." };
export default async function RootLayout({ children }) {
  const u = await currentUser();
  let cartCount = 0;
  if (u) { try { const r = await sql`SELECT count(*)::int c FROM cart_items WHERE user_id=${u.id}`; cartCount = r[0].c; } catch {} }
  return (
    <html lang="en"><body>
      <header className="top"><div className="topin">
        <a className="logo" href="/">Re<span>Fone</span></a>
        <nav className="topnav">
          <a href="/">Store</a><a href="/sell">Sell your phone</a><a href="/compare">Compare</a>
          {u ? <>
            <a href="/cart">Cart ({cartCount})</a><a href="/orders">My orders</a>
            {u.role === "admin" && <a href="/admin">Admin</a>}
            <span className="small">Hi, {u.name} ({u.role})</span>
            <form action="/api/auth/logout" method="post" style={{display:"inline"}}><button className="secondary" style={{padding:"6px 12px"}}>Log out</button></form>
          </> : <><a href="/login">Log in</a><a className="pill" href="/signup">Sign up</a></>}
        </nav>
      </div></header>
      <main className="wrap">{children}</main>
      <footer style={{textAlign:"center",padding:24}} className="muted small">ReFone · Every phone is one-of-a-kind · 40-point check · Warranty on every phone · Fake-payment demo store</footer>
    </body></html>
  );
}
