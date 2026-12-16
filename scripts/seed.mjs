import { neon } from "@neondatabase/serverless";
import crypto from "node:crypto";
import fs from "node:fs";
const env = fs.readFileSync(new URL("../.env.local", import.meta.url), "utf8");
const url = env.match(/DATABASE_URL=(.+)/)[1].trim();
const sql = neon(url);
function hashPw(pw){ const salt=crypto.randomBytes(16).toString("hex"); return salt+":"+crypto.scryptSync(pw,salt,64).toString("hex"); }

await sql`DROP TABLE IF EXISTS order_items,returns,sell_requests,cart_items,sessions,orders,quote_table,listings,users CASCADE`;
await sql`CREATE TABLE users(id SERIAL PRIMARY KEY,name TEXT NOT NULL,email TEXT UNIQUE NOT NULL,pw_hash TEXT NOT NULL,role TEXT NOT NULL DEFAULT 'user' CHECK(role IN ('user','admin')),created_at TIMESTAMPTZ DEFAULT now())`;
await sql`CREATE TABLE sessions(token TEXT PRIMARY KEY,user_id INT REFERENCES users(id) ON DELETE CASCADE,expires_at TIMESTAMPTZ NOT NULL)`;
await sql`CREATE TABLE listings(id SERIAL PRIMARY KEY,brand TEXT NOT NULL,model TEXT NOT NULL,grade TEXT CHECK(grade IN ('A','B','C')),battery_health INT NOT NULL,storage_gb INT NOT NULL,colour TEXT NOT NULL,warranty_months INT NOT NULL,price INT NOT NULL,image_url TEXT,notes TEXT DEFAULT '',status TEXT NOT NULL DEFAULT 'available' CHECK(status IN ('available','sold')),created_at TIMESTAMPTZ DEFAULT now())`;
await sql`CREATE TABLE cart_items(user_id INT REFERENCES users(id) ON DELETE CASCADE,listing_id INT REFERENCES listings(id) ON DELETE CASCADE,added_at TIMESTAMPTZ DEFAULT now(),PRIMARY KEY(user_id,listing_id))`;
await sql`CREATE TABLE orders(id SERIAL PRIMARY KEY,user_id INT REFERENCES users(id) ON DELETE CASCADE,total INT NOT NULL,name TEXT,address TEXT,city TEXT,pincode TEXT,payment_status TEXT DEFAULT 'paid (fake)',created_at TIMESTAMPTZ DEFAULT now(),delivered_at TIMESTAMPTZ)`;
await sql`CREATE TABLE order_items(order_id INT REFERENCES orders(id) ON DELETE CASCADE,listing_id INT UNIQUE REFERENCES listings(id),price INT NOT NULL)`;
await sql`CREATE TABLE returns(id SERIAL PRIMARY KEY,order_id INT REFERENCES orders(id) ON DELETE CASCADE,user_id INT REFERENCES users(id),reason TEXT,status TEXT DEFAULT 'requested',created_at TIMESTAMPTZ DEFAULT now())`;
await sql`CREATE TABLE sell_requests(id SERIAL PRIMARY KEY,user_id INT REFERENCES users(id),model TEXT,condition TEXT,quote INT,notes TEXT DEFAULT '',created_at TIMESTAMPTZ DEFAULT now())`;
await sql`CREATE TABLE quote_table(id SERIAL PRIMARY KEY,model TEXT NOT NULL,condition TEXT NOT NULL,price INT NOT NULL,UNIQUE(model,condition))`;

const admin = await sql`INSERT INTO users(name,email,pw_hash,role) VALUES('ReFone Admin','admin@refone.in',${hashPw("admin123")},'admin') RETURNING id`;
const shopper = await sql`INSERT INTO users(name,email,pw_hash,role) VALUES('Demo Shopper','shopper@refone.in',${hashPw("shopper123")},'user') RETURNING id`;

const IMG={
 apple:"https://images.unsplash.com/photo-1510557880182-3d4d3cba35a5?w=900",
 apple2:"https://images.unsplash.com/photo-1592750475338-74cb14b21085?w=900",
 samsung:"https://images.unsplash.com/photo-1610945415295-d9bbf067e59c?w=900",
 pixel:"https://images.unsplash.com/photo-1598327105666-5b89351aff97?w=900",
 oneplus:"https://images.unsplash.com/photo-1565849904461-04a58ad377e0?w=900",
 phone:"https://images.unsplash.com/photo-1511707171634-5f897ff02aa9?w=900",
 phone2:"https://images.unsplash.com/photo-1580910051074-3eb694886505?w=900",
 phone3:"https://images.unsplash.com/photo-1601784551446-20c9e07cdbdb?w=900",
};
// [brand,model,grade,batt,storage,colour,warranty,price,imgKey,notes]
const SEED=[
["Apple","iPhone 13","A",94,128,"Midnight",12,32900,"apple","Looks brand new, battery cycle low"],
["Apple","iPhone 12","A",91,128,"Blue",6,24900,"apple2","No scratches found"],
["Apple","iPhone 12","B",86,64,"Black",6,18500,"apple","Light marks on frame"],
["Apple","iPhone 11","B",84,128,"White",6,14900,"apple2","Minor scuff on corner"],
["Apple","iPhone 11","C",79,64,"Purple",3,9500,"apple","Visible scratches, works perfectly"],
["Apple","iPhone 14","A",96,256,"Starlight",12,47900,"apple2",""],
["Samsung","Galaxy S22","A",92,128,"Phantom Black",12,28900,"samsung",""],
["Samsung","Galaxy S21","B",85,256,"Violet",6,16900,"samsung","Light scratches on back"],
["Samsung","Galaxy A54","A",93,128,"Lime",12,18900,"phone",""],
["Samsung","Galaxy S20","C",78,128,"Grey",3,8900,"phone2","Dents on frame, best value"],
["Samsung","Galaxy Z Flip 4","B",87,256,"Bora Purple",6,24900,"phone3","Folds fine, crease visible"],
["Google","Pixel 7","A",95,128,"Snow",12,26900,"pixel",""],
["Google","Pixel 6a","B",88,128,"Sage",6,15900,"pixel","Small mark near charging port"],
["Google","Pixel 8","A",97,256,"Hazel",12,39900,"pixel","Battery excellent"],
["Google","Pixel 6","C",80,128,"Sorta Seafoam",3,11900,"phone","Scratches on screen edges"],
["OnePlus","OnePlus 11R","A",94,256,"Galactic Grey",12,22900,"oneplus",""],
["OnePlus","OnePlus 10 Pro","B",86,128,"Volcanic Black",6,17500,"oneplus","Light frame marks"],
["OnePlus","Nord 3","A",93,128,"Tempest Grey",12,13900,"phone2",""],
["OnePlus","9 Pro","C",81,256,"Morning Mist",3,10900,"oneplus","Back scuffed"],
["Xiaomi","Xiaomi 13 Pro","A",95,256,"Ceramic White",12,29900,"phone3",""],
["Xiaomi","Redmi Note 12","B",89,128,"Onyx Grey",6,8990,"phone",""],
["Xiaomi","Poco X5 Pro","A",92,128,"Yellow",12,12900,"phone2",""],
["Xiaomi","Redmi 10","C",77,64,"Carbon Black",3,5490,"phone3","Working, well used"],
["Nothing","Nothing Phone (1)","B",88,128,"White",6,14900,"phone","Glyph lights all working"],
["Nothing","Nothing Phone (2)","A",96,256,"Dark Grey",12,27900,"phone2",""],
["Apple","iPhone XR","C",76,64,"Coral",3,6990,"apple","Face ID & battery replaced check passed"],
["Samsung","Galaxy A34","A",91,128,"Awesome Silver",12,16900,"samsung",""],
["Google","Pixel 7a","B",90,128,"Charcoal",6,19900,"pixel",""],
];
for(const s of SEED){
  await sql`INSERT INTO listings(brand,model,grade,battery_health,storage_gb,colour,warranty_months,price,image_url,notes) VALUES(${s[0]},${s[1]},${s[2]},${s[3]},${s[4]},${s[5]},${s[6]},${s[7]},${IMG[s[8]]},${s[9]})`;
}
// Grade A under 20000 must exist for the "Done when" test: OnePlus Nord 3 (13900) & Samsung A54 & Poco & Poco etc. yes.

const quotes=[["iPhone 11","Like new",12000],["iPhone 11","Good",9500],["iPhone 11","Fair",7000],["iPhone 11","Damaged screen",4000],
["iPhone 12","Like new",17000],["iPhone 12","Good",13500],["iPhone 12","Fair",10000],["iPhone 12","Damaged screen",6000],
["iPhone 13","Like new",23000],["iPhone 13","Good",18500],["iPhone 13","Fair",14000],["iPhone 13","Damaged screen",9000],
["Galaxy S21","Like new",11000],["Galaxy S21","Good",8500],["Galaxy S21","Fair",6000],["Galaxy S21","Damaged screen",3500],
["Pixel 6a","Like new",10000],["Pixel 6a","Good",7500],["Pixel 6a","Fair",5500],["Pixel 6a","Damaged screen",3000]];
for(const q of quotes) await sql`INSERT INTO quote_table(model,condition,price) VALUES(${q[0]},${q[1]},${q[2]})`;

// Demo past order for shopper (delivered 2 days ago) using a seeded sold listing
const one = await sql`SELECT id,price FROM listings WHERE model='Redmi 10' LIMIT 1`;
await sql`UPDATE listings SET status='sold' WHERE id=${one[0].id}`;
const ord = await sql`INSERT INTO orders(user_id,total,name,address,city,pincode,created_at,delivered_at) VALUES(${shopper[0].id},${one[0].price},'Demo Shopper','12 MG Road','Bengaluru','560001',now()-interval '4 days',now()-interval '2 days') RETURNING id`;
await sql`INSERT INTO order_items(order_id,listing_id,price) VALUES(${ord[0].id},${one[0].id},${one[0].price})`;

const counts = await sql`SELECT (SELECT count(*) FROM listings) listings,(SELECT count(*) FROM listings WHERE status='available') available,(SELECT count(DISTINCT brand) FROM listings) brands,(SELECT count(*) FROM quote_table) quotes`;
console.log("SEEDED", JSON.stringify(counts[0]));
