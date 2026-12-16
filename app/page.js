import { sql, inr } from "../lib/db";
export const dynamic = "force-dynamic";
export default async function Home({ searchParams }) {
  const sp = await searchParams;
  const q = (sp.q || "").trim(), brand = sp.brand || "", grade = sp.grade || "", storage = sp.storage || "", maxPrice = sp.maxPrice || "";
  let rows = await sql`SELECT * FROM listings WHERE status='available' ORDER BY created_at DESC`;
  const brands = [...new Set(rows.map(r => r.brand))].sort();
  const storages = [...new Set(rows.map(r => r.storage_gb))].sort((a,b)=>a-b);
  if (q) rows = rows.filter(r => (r.brand+" "+r.model+" "+r.colour).toLowerCase().includes(q.toLowerCase()));
  if (brand) rows = rows.filter(r => r.brand === brand);
  if (grade) rows = rows.filter(r => r.grade === grade);
  if (storage) rows = rows.filter(r => String(r.storage_gb) === String(storage));
  if (maxPrice) rows = rows.filter(r => r.price <= Number(maxPrice));
  const sort = sp.sort || "";
  if (sort==="low") rows.sort((a,b)=>a.price-b.price); if (sort==="high") rows.sort((a,b)=>b.price-a.price); if (sort==="batt") rows.sort((a,b)=>b.battery_health-a.battery_health);
  return (<>
    <section className="hero"><h1>A great phone, checked once — for you only.</h1>
      <p>Every ReFone listing is a single, real phone with its own grade, battery health and warranty. When it's sold, it's gone. No endless stock, no surprises.</p>
      <div className="badges"><span>✓ 40-point check</span><span>✓ Grade A / B / C explained</span><span>✓ Battery health shown</span><span>✓ Warranty on every phone</span><span>✓ 7-day returns</span></div>
    </section>
    {sp.denied && <div className="err">That page is for admins only. Your role is saved in the database and checked on the server.</div>}
    <form className="filters" method="get">
      <div className="fgroup"><label>Search</label><input name="q" defaultValue={q} placeholder="e.g. iPhone, Pixel, blue…"/></div>
      <div className="fgroup"><label>Brand</label><select name="brand" defaultValue={brand}><option value="">All brands</option>{brands.map(b=><option key={b}>{b}</option>)}</select></div>
      <div className="fgroup"><label>Grade</label><select name="grade" defaultValue={grade}><option value="">All grades</option><option>A</option><option>B</option><option>C</option></select></div>
      <div className="fgroup"><label>Storage</label><select name="storage" defaultValue={storage}><option value="">Any</option>{storages.map(s=><option key={s} value={s}>{s} GB</option>)}</select></div>
      <div className="fgroup"><label>Max price ₹</label><input name="maxPrice" type="number" defaultValue={maxPrice} placeholder="20000"/></div>
      <div className="fgroup"><label>Sort</label><select name="sort" defaultValue={sort}><option value="">Newest</option><option value="low">Price: low → high</option><option value="high">Price: high → low</option><option value="batt">Battery health</option></select></div>
      <button type="submit">Apply filters</button><a className="btn secondary" href="/">Clear</a>
    </form>
    <p className="muted">{rows.length} unique phone{rows.length!==1?"s":""} available right now. Try it: filter <b>Grade A</b> + max price <b>20000</b>.</p>
    <div className="grid">{rows.map(l=>(
      <article className="card" key={l.id}>
        <a href={`/product/${l.id}`} aria-label={l.brand+" "+l.model}><img src={l.image_url} alt={l.brand+" "+l.model} loading="lazy"/></a>
        <div className="b">
          <span className={`tag ${l.grade==="B"?"amber":l.grade==="C"?"red":""}`}>Grade {l.grade}</span><span className="tag">{l.battery_health}% battery</span>
          <h3><a href={`/product/${l.id}`}>{l.brand} {l.model}</a></h3>
          <p className="small muted">{l.storage_gb} GB · {l.colour} · {l.warranty_months} mo warranty</p>
          <p className="price">{inr(l.price)}</p>
          <div className="flex"><a className="btn" href={`/product/${l.id}`}>View this phone</a>
          <form action="/api/cart/add" method="post"><input type="hidden" name="listing_id" value={l.id}/><button className="secondary" type="submit">Add to cart</button></form></div>
          <p className="small muted">Only 1 exists — once sold, it's gone.</p>
        </div></article>))}
    </div>
    {rows.length===0 && <div className="panel">No phones match those filters. Try clearing one filter.</div>}
  </>);
}
