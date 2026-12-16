export default async function Page({searchParams}){ const sp=await searchParams; return(<><h1>Log in to ReFone</h1>
{sp.err&&<div className="err">{sp.err}</div>}
<div className="panel"><form className="stack" action="/api/auth" method="post">
<input type="hidden" name="mode" value="login"/><input type="hidden" name="next" value={sp.next||"/"}/>
<div><label>Email</label><input name="email" type="email" required placeholder="shopper@refone.in"/></div>
<div><label>Password</label><input name="password" type="password" required placeholder="shopper123"/></div>
<button type="submit">Log in</button></form>
<p className="small muted">Demo: shopper@refone.in / shopper123 &nbsp;·&nbsp; admin@refone.in / admin123</p>
<p>New here? <a href="/signup">Create an account</a></p></div></>)}
