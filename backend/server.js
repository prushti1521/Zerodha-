require("dotenv").config();

const crypto = require("crypto");
const fs = require("fs");
const path = require("path");
const bcrypt = require("bcryptjs");
const connectPgSimple = require("connect-pg-simple");
const cors = require("cors");
const express = require("express");
const session = require("express-session");
const { Pool } = require("pg");

const PORT = Number(process.env.PORT) || 3002;
const isProduction = process.env.NODE_ENV === "production";
const sessionSecret = process.env.SESSION_SECRET || (isProduction ? "" : crypto.randomBytes(32).toString("hex"));
const allowedOrigins = (process.env.CORS_ORIGINS || "http://localhost:3000,http://localhost:3001")
  .split(",")
  .map((origin) => origin.trim())
  .filter(Boolean);

if (!process.env.DATABASE_URL) {
  console.error("DATABASE_URL is required. Copy .env.example to .env and configure PostgreSQL.");
  process.exit(1);
}

if (!sessionSecret) {
  console.error("SESSION_SECRET is required in production.");
  process.exit(1);
}

const pool = new Pool({
  connectionString: process.env.DATABASE_URL,
  ssl: process.env.DATABASE_SSL === "true" ? { rejectUnauthorized: false } : undefined,
});
const PgSessionStore = connectPgSimple(session);
const app = express();
const cookieName = "zerodha.sid";
const cookieSameSite = process.env.COOKIE_SAME_SITE || "lax";
const cookieSecure = isProduction || process.env.COOKIE_SECURE === "true";

if (process.env.TRUST_PROXY === "true") {
  app.set("trust proxy", 1);
}

app.use(cors({
  origin(origin, callback) {
    callback(null, !origin || allowedOrigins.includes(origin));
  },
  credentials: true,
}));
app.use(express.json({ limit: "10kb" }));

app.use((req, res, next) => {
  res.setHeader("X-Content-Type-Options", "nosniff");
  res.setHeader("X-Frame-Options", "DENY");
  res.setHeader("Referrer-Policy", "strict-origin-when-cross-origin");
  next();
});

const rateBuckets = new Map();
const RATE_LIMIT_MAX = Number(process.env.RATE_LIMIT_MAX || 240);
function rateLimit(req, res, next) {
  const key = req.ip || "local";
  const now = Date.now();
  const windowStart = now - 60_000;
  const entries = (rateBuckets.get(key) || []).filter((t) => t > windowStart);
  if (entries.length >= RATE_LIMIT_MAX) {
    return res.status(429).json({ error: "Too many requests. Please retry shortly." });
  }
  entries.push(now);
  rateBuckets.set(key, entries);
  next();
}
app.use(["/auth", "/newOrder", "/funds"], rateLimit);
app.use(session({
  name: cookieName,
  store: new PgSessionStore({ pool, createTableIfMissing: true }),
  secret: sessionSecret,
  resave: false,
  saveUninitialized: false,
  cookie: {
    httpOnly: true,
    sameSite: cookieSameSite,
    secure: cookieSecure,
    maxAge: 7 * 24 * 60 * 60 * 1000,
  },
}));

const asyncRoute = (handler) => (req, res, next) => {
  Promise.resolve(handler(req, res, next)).catch(next);
};

function requireAuth(req, res, next) {
  if (!req.session.userId) {
    return res.status(401).json({ error: "Sign in to continue." });
  }
  next();
}

function establishSession(req, userId) {
  return new Promise((resolve, reject) => {
    req.session.regenerate((regenerateError) => {
      if (regenerateError) return reject(regenerateError);
      req.session.userId = userId;
      req.session.save((saveError) => {
        if (saveError) return reject(saveError);
        resolve();
      });
    });
  });
}

async function updateDemoFunds(userId, amount, mode) {
  const client = await pool.connect();
  try {
    await client.query("BEGIN");
    await client.query(
      "INSERT INTO demo_funds (user_id) VALUES ($1) ON CONFLICT (user_id) DO NOTHING",
      [userId],
    );
    const balanceResult = await client.query(
      "SELECT balance::text AS balance FROM demo_funds WHERE user_id = $1 FOR UPDATE",
      [userId],
    );
    const currentBalance = Math.round(Number(balanceResult.rows[0].balance)*100);
    const cents = Math.round(amount*100);
    if (mode === "WITHDRAW" && currentBalance < cents) {
      await client.query("ROLLBACK");
      return null;
    }

    const nextBalance = ((mode === "ADD" ? currentBalance + cents : currentBalance - cents)/100).toFixed(2);
    await client.query(
      "UPDATE demo_funds SET balance = $2, updated_at = NOW() WHERE user_id = $1",
      [userId, nextBalance],
    );
    const transactionResult = await client.query(
      `INSERT INTO demo_fund_transactions (user_id, mode, amount, balance_after)
       VALUES ($1, $2, $3, $4)
       RETURNING id, mode, amount::double precision AS amount,
                 balance_after::double precision AS "balanceAfter", created_at`,
      [userId, mode, amount, nextBalance],
    );
    await client.query("COMMIT");
    return transactionResult.rows[0];
  } catch (error) {
    await client.query("ROLLBACK").catch(() => {});
    throw error;
  } finally {
    client.release();
  }
}

async function executeOrder(userId, name, quantity, price, mode, key) {
  const client = await pool.connect();
  try {
    await client.query("BEGIN");
    await client.query("SELECT id FROM users WHERE id = $1 FOR UPDATE", [userId]);
    if (key) {
      const previous = await client.query("SELECT id,name,qty,price::double precision AS price,mode,created_at FROM orders WHERE user_id=$1 AND idempotency_key=$2",[userId,key]);
      if (previous.rowCount) {
        const order=previous.rows[0];
        await client.query("ROLLBACK");
        if(order.name!==name || order.qty!==quantity || order.price!==price || order.mode!==mode) return {error:"Idempotency key already used for different order"};
        return {order};
      }
    }
    await client.query(
      "INSERT INTO demo_funds (user_id) VALUES ($1) ON CONFLICT (user_id) DO NOTHING",
      [userId],
    );
    const fundsResult = await client.query(
      "SELECT balance::text AS balance FROM demo_funds WHERE user_id = $1 FOR UPDATE",
      [userId],
    );
    const balance = Math.round(Number(fundsResult.rows[0].balance)*100);
    const holdingResult = await client.query(
      `SELECT id, qty::double precision AS qty, avg::double precision AS avg
       FROM holdings WHERE user_id = $1 AND name = $2 ORDER BY id LIMIT 1 FOR UPDATE`,
      [userId, name],
    );
    const holding = holdingResult.rows[0];
    const orderCents = quantity * Math.round(price*100);
    const orderValue = orderCents/100;

    if (mode === "BUY" && balance < orderCents) {
      await client.query("ROLLBACK");
      return { error: "Not enough demo funds. Add demo funds before buying." };
    }
    if (mode === "SELL" && (!holding || holding.qty < quantity)) {
      await client.query("ROLLBACK");
      return { error: "Not enough shares available to sell." };
    }

    const nextBalance = ((mode === "BUY" ? balance - orderCents : balance + orderCents)/100).toFixed(2);
    await client.query(
      "UPDATE demo_funds SET balance = $2, updated_at = NOW() WHERE user_id = $1",
      [userId, nextBalance],
    );

    if (mode === "BUY") {
      const nextQuantity = Number(holding?.qty || 0) + quantity;
      const nextAverage = holding
        ? ((holding.qty * holding.avg) + orderValue) / nextQuantity
        : price;
      const net = nextAverage > 0 ? ((price - nextAverage) / nextAverage) * 100 : 0;
      const values = [nextQuantity, nextAverage, price, `${net >= 0 ? "+" : ""}${net.toFixed(2)}%`, price < nextAverage, userId, name];

      if (holding) {
        await client.query(
          `UPDATE holdings SET qty = $1, avg = $2, price = $3, net = $4,
                               day = '0.00%', is_loss = $5
           WHERE id = $6 AND user_id = $7`,
          [...values.slice(0, 5), holding.id, userId],
        );
      } else {
        await client.query(
          `INSERT INTO holdings (user_id, name, qty, avg, price, net, day, is_loss)
           VALUES ($6, $7, $1, $2, $3, $4, '0.00%', $5)`,
          values,
        );
      }
    } else if (holding.qty === quantity) {
      await client.query("DELETE FROM holdings WHERE id = $1 AND user_id = $2", [holding.id, userId]);
    } else {
      const nextQuantity = holding.qty - quantity;
      const net = holding.avg > 0 ? ((price - holding.avg) / holding.avg) * 100 : 0;
      await client.query(
        `UPDATE holdings SET qty = $1, price = $2, net = $3, day = '0.00%', is_loss = $4
         WHERE id = $5 AND user_id = $6`,
        [nextQuantity, price, `${net >= 0 ? "+" : ""}${net.toFixed(2)}%`, price < holding.avg, holding.id, userId],
      );
    }

    const orderResult = await client.query(
      `INSERT INTO orders (user_id, name, qty, price, mode, idempotency_key)
       VALUES ($1, $2, $3, $4, $5, $6)
       RETURNING id, name, qty, price::double precision AS price, mode, created_at`,
      [userId, name, quantity, price, mode, key || null],
    );
    await client.query(
      `INSERT INTO demo_fund_transactions (user_id, mode, amount, balance_after)
       VALUES ($1, $2, $3, $4)`,
      [userId, mode, orderValue, nextBalance],
    );
    await client.query("COMMIT");
    return { order: orderResult.rows[0] };
  } catch (error) {
    await client.query("ROLLBACK").catch(() => {});
    throw error;
  } finally {
    client.release();
  }
}

app.get("/health", asyncRoute(async (req, res) => {
  await pool.query("SELECT 1");
  res.json({ status: "ok", database: "connected" });
}));

app.post("/auth/signup", asyncRoute(async (req, res) => {
  const name = typeof req.body.name === "string" ? req.body.name.trim() : "";
  const email = typeof req.body.email === "string" ? req.body.email.trim().toLowerCase() : "";
  const password = typeof req.body.password === "string" ? req.body.password : "";

  if (name.length < 2 || name.length > 100 || !/^\S+@\S+\.\S+$/.test(email)) {
    return res.status(400).json({ error: "Enter a name and a valid email address." });
  }
  if (password.length < 8 || password.length > 128) {
    return res.status(400).json({ error: "Password must be between 8 and 128 characters." });
  }

  const passwordHash = await bcrypt.hash(password, 12);
  let user;
  try {
    const result = await pool.query(
      "INSERT INTO users (name, email, password_hash) VALUES ($1, $2, $3) RETURNING id, name, email",
      [name, email, passwordHash],
    );
    user = result.rows[0];
  } catch (error) {
    if (error.code === "23505") {
      return res.status(409).json({ error: "An account with that email already exists." });
    }
    throw error;
  }

  await establishSession(req, user.id);
  res.status(201).json({ user });
}));

app.post("/auth/login", asyncRoute(async (req, res) => {
  const email = typeof req.body.email === "string" ? req.body.email.trim().toLowerCase() : "";
  const password = typeof req.body.password === "string" ? req.body.password : "";
  const result = await pool.query(
    "SELECT id, name, email, password_hash FROM users WHERE email = $1",
    [email],
  );
  const user = result.rows[0];

  if (!user || !(await bcrypt.compare(password, user.password_hash))) {
    return res.status(401).json({ error: "Email or password is incorrect." });
  }

  await establishSession(req, user.id);
  res.json({ user: { id: user.id, name: user.name, email: user.email } });
}));

app.get("/auth/me", requireAuth, asyncRoute(async (req, res) => {
  const result = await pool.query(
    "SELECT id, name, email FROM users WHERE id = $1",
    [req.session.userId],
  );
  if (!result.rows[0]) {
    return res.status(401).json({ error: "Sign in to continue." });
  }
  res.json({ user: result.rows[0] });
}));

app.post("/auth/logout", asyncRoute(async (req, res) => {
  if (!req.session) return res.sendStatus(204);
  await new Promise((resolve, reject) => {
    req.session.destroy((error) => (error ? reject(error) : resolve()));
  });
  res.clearCookie(cookieName, { httpOnly: true, sameSite: cookieSameSite, secure: cookieSecure });
  res.sendStatus(204);
}));

app.get("/funds", requireAuth, asyncRoute(async (req, res) => {
  await pool.query(
    "INSERT INTO demo_funds (user_id) VALUES ($1) ON CONFLICT (user_id) DO NOTHING",
    [req.session.userId],
  );
  const [balanceResult, transactionsResult] = await Promise.all([
    pool.query(
      "SELECT balance::double precision AS balance FROM demo_funds WHERE user_id = $1",
      [req.session.userId],
    ),
    pool.query(
      `SELECT id, mode, amount::double precision AS amount,
              balance_after::double precision AS "balanceAfter", created_at
       FROM demo_fund_transactions WHERE user_id = $1 ORDER BY created_at DESC LIMIT 50`,
      [req.session.userId],
    ),
  ]);
  res.json({
    balance: balanceResult.rows[0].balance,
    transactions: transactionsResult.rows,
  });
}));

app.post("/funds/:operation", requireAuth, asyncRoute(async (req, res) => {
  const mode = req.params.operation === "deposit"
    ? "ADD"
    : req.params.operation === "withdraw" ? "WITHDRAW" : null;
  const amount = Number(req.body.amount);

  if (!mode || !Number.isFinite(amount) || amount <= 0 || amount > 1000000 ||
      Math.abs(amount * 100 - Math.round(amount * 100)) > 1e-7) {
    return res.status(400).json({ error: "Enter an amount from 0.01 to 1,000,000 with up to two decimals." });
  }

  const transaction = await updateDemoFunds(req.session.userId, amount, mode);
  if (!transaction) {
    return res.status(400).json({ error: "Demo balance is too low for this withdrawal." });
  }
  res.status(201).json({ transaction });
}));

app.get("/allHoldings", requireAuth, asyncRoute(async (req, res) => {
  const result = await pool.query(
    `SELECT id, name, qty::double precision AS qty, avg::double precision AS avg,
            price::double precision AS price, net, day, is_loss AS "isLoss"
     FROM holdings WHERE user_id = $1 ORDER BY id`,
    [req.session.userId],
  );
  res.json(result.rows);
}));

app.get("/allPositions", requireAuth, asyncRoute(async (req, res) => {
  const result = await pool.query(
    `SELECT id, product, name, qty::double precision AS qty, avg::double precision AS avg,
            price::double precision AS price, net, day, is_loss AS "isLoss"
     FROM positions WHERE user_id = $1 ORDER BY id`,
    [req.session.userId],
  );
  res.json(result.rows);
}));

app.get("/allOrders", requireAuth, asyncRoute(async (req, res) => {
  const mode = ["BUY", "SELL"].includes(req.query.mode) ? req.query.mode : null;
  const search = typeof req.query.q === "string" && req.query.q.trim() ? `%${req.query.q.trim()}%` : null;
  const limit = req.query.limit ? Math.min(200, Math.max(1, Number(req.query.limit))) : null;
  const offset = req.query.offset ? Math.max(0, Number(req.query.offset)) : 0;

  const params = [req.session.userId];
  const filters = ["user_id = $1"];
  if (mode) {
    params.push(mode);
    filters.push(`mode = $${params.length}`);
  }
  if (search) {
    params.push(search);
    filters.push(`name ILIKE $${params.length}`);
  }
  let sql = `SELECT id, name, qty, price::double precision AS price, mode, created_at
             FROM orders WHERE ${filters.join(" AND ")} ORDER BY created_at DESC`;
  if (limit) {
    params.push(limit, offset);
    sql += ` LIMIT $${params.length - 1} OFFSET $${params.length}`;
  }
  const result = await pool.query(sql, params);
  res.json(result.rows);
}));

app.post("/newOrder", requireAuth, asyncRoute(async (req, res) => {
  const { name, qty, price, mode } = req.body;
  const quantity = Number(qty);
  const orderPrice = Number(price);

  if (typeof name !== "string" || !name.trim() || name.trim().length > 100 ||
      !Number.isSafeInteger(quantity) || quantity <= 0 || !Number.isFinite(orderPrice) ||
      orderPrice <= 0 || !["BUY", "SELL"].includes(mode)) {
    return res.status(400).json({ error: "Invalid order details." });
  }

  const key=req.get("Idempotency-Key");
  if (key && !/^[A-Za-z0-9_-]{1,128}$/.test(key)) return res.status(400).json({error:"Invalid idempotency key"});
  if (quantity > 1000000 || orderPrice > 1000000 || Math.abs(orderPrice*100-Math.round(orderPrice*100))>1e-7) return res.status(400).json({error:"Order exceeds limits or price precision"});
  const result = await executeOrder(req.session.userId, name.trim(), quantity, orderPrice, mode,key);
  if (result.error) {
    return res.status(400).json({ error: result.error });
  }
  res.status(201).json(result.order);
}));

const ANALYTICS_API_URL = (process.env.ANALYTICS_API_URL || "http://127.0.0.1:8000").replace(/\/+$/, "");

app.use("/api/analytics", requireAuth, asyncRoute(async (req, res) => {
  const analyticsKey = process.env.ANALYTICS_API_KEY || "";
  if (!analyticsKey) {
    return res.status(503).json({ error: "Analytics service is not configured on the server." });
  }
  const targetUrl = `${ANALYTICS_API_URL}${req.url}`;
  const headers = { "X-Analytics-Key": analyticsKey };
  if (req.method !== "GET" && req.method !== "HEAD") {
    headers["Content-Type"] = "application/json";
  }
  const upstream = await fetch(targetUrl, {
    method: req.method,
    headers,
    body: req.method !== "GET" && req.method !== "HEAD" ? JSON.stringify(req.body || {}) : undefined,
  });
  const contentType = upstream.headers.get("content-type") || "application/json";
  res.status(upstream.status);
  res.setHeader("Content-Type", contentType);
  const disp = upstream.headers.get("content-disposition");
  if (disp) res.setHeader("Content-Disposition", disp);
  const buf = Buffer.from(await upstream.arrayBuffer());
  res.send(buf);
}));

app.use((error, req, res, next) => {
  console.error(error);
  if (res.headersSent) return next(error);
  res.status(500).json({ error: "The server could not complete the request." });
});

async function startServer() {
  const schema = fs.readFileSync(path.join(__dirname, "schema.sql"), "utf8");
  await pool.query(schema);
  await pool.query(fs.readFileSync(path.join(__dirname,"migrations/001_holding_integrity.sql"),"utf8"));
  app.listen(PORT, () => {
    console.log(`Backend listening on port ${PORT}; PostgreSQL connected.`);
  });
}

startServer().catch((error) => {
  console.error("Could not start the backend:", error.message);
  process.exit(1);
});