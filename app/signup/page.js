export default async function Page({searchParams}){ const sp=await searchParams; return(<><h1>Create your account</h1>
{sp.err&&<div className="err">{sp.err}</div>}
<div className="panel"><form className="stack" action="/api/auth" method="post">
<input type="hidden" name="mode" value="signup"/><input type="hidden" name="next" value={sp.next||"/"}/>
<div><label>Full name</label><input name="name" required/></div>
<div><label>Email</label><input name="email" type="email" required/></div>
<div><label>Password (6+ characters)</label><input name="password" type="password" required minLength={6}/></div>
<button type="submit">Sign up & log in</button></form>
<p className="small muted">Your role (<b>user</b>) is saved in the database. Only accounts marked <b>admin</b> can open admin pages.</p></div></>)}
