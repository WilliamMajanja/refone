"use client";
import { useState } from "react";
export default function GeoForm({items}){
  const [city,setCity]=useState(""),[pin,setPin]=useState(""),[note,setNote]=useState("");
  async function useLoc(){
    setNote("Asking browser for your location…");
    if(!navigator.geolocation){setNote("This browser has no geolocation. Type your city/pincode manually.");return;}
    navigator.geolocation.getCurrentPosition(async(pos)=>{
      const {latitude:lat,longitude:lon}=pos.coords;
      try{ const r=await fetch(`https://api.bigdatacloud.net/data/reverse-geocode-client?latitude=${lat}&longitude=${lon}&localityLanguage=en`);
        const j=await r.json(); setCity(j.city||j.locality||""); setPin(j.postcode||""); setNote(j.city?`Filled from your location: ${j.city} ${j.postcode||""}`:"Location found — city filled as best possible; check pincode."); }
      catch{ setNote(`Location: ${lat.toFixed(3)}, ${lon.toFixed(3)} — please type city/pincode.`); }
    },()=>setNote("Location permission denied — please type your city and pincode manually."));
  }
  return(<form className="stack" action="/api/checkout" method="post">
    <button type="button" className="secondary" onClick={useLoc}>📍 Use my location</button>
    {note&&<p className="small muted">{note}</p>}
    <div><label>Full name</label><input name="name" required/></div>
    <div><label>Address</label><input name="address" required placeholder="House no, street, area"/></div>
    <div><label>City</label><input name="city" required value={city} onChange={e=>setCity(e.target.value)}/></div>
    <div><label>Pincode</label><input name="pincode" required value={pin} onChange={e=>setPin(e.target.value)} placeholder="e.g. 110001"/></div>
    <div><label>Card (FAKE — demo only)</label><input name="card" defaultValue="4111 1111 1111 1111" required/></div>
    <div className="flex"><div><label>Expiry</label><input name="exp" defaultValue="12/28" required/></div><div><label>CVV</label><input name="cvv" defaultValue="123" required/></div></div>
    <button type="submit">Pay (fake) & place order</button></form>);
}
