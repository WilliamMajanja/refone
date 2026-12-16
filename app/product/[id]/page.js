import { sql, inr, explainCondition, currentUser } from "../../../lib/db";
import { notFound } from "next/navigation";
export const dynamic = "force-dynamic";
export default async function Product({ params, searchParams }) {
  const { id } = await params; const sp = await searchParams;
  const rows = await sql`SELECT * FROM listings WHERE id=${id}`;
  if (!rows[0]) notFound();
  const l = rows[0]; const bullets = explainCondition(l); const u = await currentUser();
  return (<>
    <a href="/">← Back to store</a>
    {sp.msg && <div className="err">{sp.msg}</div>}
    <div className="two" style={{marginTop:14}}>
      <div><img className="bigimg" src={l.image_url} alt={l.brand+" "+l.model}/>
        <div className="panel" style={{marginTop:16}}><h3>What Grade {l.grade} means</h3>
          <div className="gradebox">
            <div><b>Grade A — Almost new</b><p className="small">No visible scratches on screen/body in normal light. Battery usually 90%+.</p></div>
            <div><b>Grade B — Lightly used</b><p className="small">Light marks possible up close. Screen & body fully working, battery 80%+.</p></div>
            <div><b>Grade C — Well used, best value</b><p className="small">Visible scratches/dents expected. Checked & working, biggest saving.</p></div>
          </div></div></div>
      <div className="panel"><h1 style={{marginTop:0}}>{l.brand} {l.model}</h1>
        <p className="price">{inr(l.price)}</p>
        <table><tbody>
          <tr><td><b>Grade</b></td><td>{l.grade}</td></tr><tr><td><b>Battery health</b></td><td>{l.battery_health}%</td></tr>
          <tr><td><b>Storage</b></td><td>{l.storage_gb} GB</td></tr><tr><td><b>Colour</b></td><td>{l.colour}</td></tr>
          <tr><td><b>Warranty</b></td><td>{l.warranty_months} months</td></tr><tr><td><b>Status</b></td><td>{l.status==="available"?"Available — only this 1 phone":"Sold"}</td></tr>
        </tbody></table>
        <h3>🤖 AI condition explainer — what to expect</h3>
        <ul>{bullets.map((b,i)=><li key={i}>{b}</li>)}</ul>
        <p className="small muted">Generated from this phone's grade, battery health and inspector notes. {l.notes && <>Inspector note: “{l.notes}”</>}</p>
        {l.status==="available" ? <div className="flex">
          <form action="/api/cart/add" method="post"><input type="hidden" name="listing_id" value={l.id}/><button type="submit">Add to cart</button></form>
          <a className="btn secondary" href={u?"/checkout":"/login?next=/checkout"}>Buy now (fake payment)</a>
          <a className="btn secondary" href={`/compare?ids=${l.id}`}>Compare this phone</a></div>
        : <div className="err">This phone has been sold and has disappeared from the store.</div>}
        <p className="small muted">Buying needs login. Cart is saved in the database for your account.</p>
      </div></div></>);
}
