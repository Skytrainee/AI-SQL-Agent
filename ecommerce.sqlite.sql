-- ============================================================
-- SQLite 电商示例库（users / products / orders / payments）
-- 可直接运行: sqlite3 ecommerce.db < ecommerce.sqlite.sql
-- ============================================================

PRAGMA foreign_keys = ON;

-- ----------------------------
-- 1. users 用户表
-- ----------------------------
DROP TABLE IF EXISTS payments;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS users;

CREATE TABLE users (
  id            INTEGER PRIMARY KEY AUTOINCREMENT,
  username      TEXT    NOT NULL UNIQUE,
  email         TEXT    NOT NULL UNIQUE,
  phone         TEXT,
  password_hash TEXT    NOT NULL,
  nickname      TEXT,
  avatar_url    TEXT,
  gender        TEXT    CHECK (gender IN ('male', 'female', 'unknown')) DEFAULT 'unknown',
  birth_date    TEXT,
  status        TEXT    NOT NULL DEFAULT 'active'
                  CHECK (status IN ('active', 'disabled', 'pending_verify')),
  created_at    TEXT    NOT NULL DEFAULT (datetime('now')),
  updated_at    TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_status ON users(status);

-- ----------------------------
-- 2. products 商品表
-- ----------------------------
CREATE TABLE products (
  id            INTEGER PRIMARY KEY AUTOINCREMENT,
  sku           TEXT    NOT NULL UNIQUE,
  name          TEXT    NOT NULL,
  description   TEXT,
  category      TEXT    NOT NULL,
  brand         TEXT,
  price         REAL    NOT NULL CHECK (price >= 0),
  cost_price    REAL    CHECK (cost_price IS NULL OR cost_price >= 0),
  stock_qty     INTEGER NOT NULL DEFAULT 0 CHECK (stock_qty >= 0),
  weight_grams  INTEGER,
  is_active     INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
  created_at    TEXT    NOT NULL DEFAULT (datetime('now')),
  updated_at    TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX idx_products_category ON products(category);
CREATE INDEX idx_products_active ON products(is_active);

-- ----------------------------
-- 3. orders 订单表
--    使用 items_json 存储明细（避免第5张表，仍贴近真实场景）
-- ----------------------------
CREATE TABLE orders (
  id                 INTEGER PRIMARY KEY AUTOINCREMENT,
  order_no           TEXT    NOT NULL UNIQUE,
  user_id            INTEGER NOT NULL,
  status             TEXT    NOT NULL DEFAULT 'pending_payment'
                       CHECK (status IN (
                         'pending_payment', 'paid', 'shipped',
                         'completed', 'cancelled', 'refunding', 'refunded'
                       )),
  currency           TEXT    NOT NULL DEFAULT 'CNY',
  subtotal_amount    REAL    NOT NULL CHECK (subtotal_amount >= 0),
  shipping_fee       REAL    NOT NULL DEFAULT 0 CHECK (shipping_fee >= 0),
  discount_amount    REAL    NOT NULL DEFAULT 0 CHECK (discount_amount >= 0),
  total_amount       REAL    NOT NULL CHECK (total_amount >= 0),
  items_json         TEXT    NOT NULL,
  receiver_name      TEXT    NOT NULL,
  receiver_phone     TEXT    NOT NULL,
  receiver_province  TEXT,
  receiver_city      TEXT,
  receiver_district  TEXT,
  receiver_address   TEXT    NOT NULL,
  buyer_remark       TEXT,
  shipped_at         TEXT,
  completed_at       TEXT,
  cancelled_at       TEXT,
  cancel_reason      TEXT,
  created_at         TEXT    NOT NULL DEFAULT (datetime('now')),
  updated_at         TEXT    NOT NULL DEFAULT (datetime('now')),
  FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE INDEX idx_orders_user ON orders(user_id);
CREATE INDEX idx_orders_status ON orders(status);
CREATE INDEX idx_orders_created ON orders(created_at);

-- ----------------------------
-- 4. payments 支付表
-- ----------------------------
CREATE TABLE payments (
  id               INTEGER PRIMARY KEY AUTOINCREMENT,
  payment_no       TEXT    NOT NULL UNIQUE,
  order_id         INTEGER NOT NULL,
  user_id          INTEGER NOT NULL,
  channel          TEXT    NOT NULL
                     CHECK (channel IN ('alipay', 'wechat', 'unionpay', 'balance', 'cod')),
  amount           REAL    NOT NULL CHECK (amount > 0),
  currency         TEXT    NOT NULL DEFAULT 'CNY',
  status           TEXT    NOT NULL DEFAULT 'pending'
                     CHECK (status IN ('pending', 'success', 'failed', 'closed', 'refunded')),
  third_party_txn_id TEXT,
  paid_at          TEXT,
  failure_code     TEXT,
  failure_msg      TEXT,
  raw_callback     TEXT,
  created_at       TEXT    NOT NULL DEFAULT (datetime('now')),
  updated_at       TEXT    NOT NULL DEFAULT (datetime('now')),
  FOREIGN KEY (order_id) REFERENCES orders(id),
  FOREIGN KEY (user_id)  REFERENCES users(id)
);

CREATE INDEX idx_payments_order ON payments(order_id);
CREATE INDEX idx_payments_user ON payments(user_id);
CREATE INDEX idx_payments_status ON payments(status);

-- ============================================================
-- 测试数据（共 20 条记录：5 用户 + 8 商品 + 4 订单 + 3 支付）
-- ============================================================

INSERT INTO users (username, email, phone, password_hash, nickname, gender, birth_date, status, created_at) VALUES
('zhangwei', 'zhangwei@example.com', '13800138001', '$2b$12$abcdefghijklmnopqrstuv', '张伟', 'male', '1990-05-12', 'active', '2025-01-10 09:00:00'),
('li_na', 'lina@example.com', '13800138002', '$2b$12$abcdefghijklmnopqrstuv', '李娜', 'female', '1992-08-22', 'active', '2025-01-11 10:15:00'),
('wang_lei', 'wanglei@example.com', '13800138003', '$2b$12$abcdefghijklmnopqrstuv', '王磊', 'male', '1988-11-03', 'active', '2025-02-01 14:20:00'),
('chen_jing', 'chenjing@example.com', '13900139001', '$2b$12$abcdefghijklmnopqrstuv', '陈静', 'female', '1995-03-18', 'pending_verify', '2025-03-05 16:00:00'),
('liu_yang', 'liuyang@example.com', '13700137001', '$2b$12$abcdefghijklmnopqrstuv', '刘洋', 'unknown', NULL, 'active', '2025-03-20 11:30:00');

INSERT INTO products (sku, name, description, category, brand, price, cost_price, stock_qty, weight_grams, is_active, created_at) VALUES
('SKU-PHONE-001', '智能手机 Pro 128G', '6.7 英寸 OLED，支持 5G', '手机数码', 'NovaTech', 4299.00, 3100.00, 120, 195, 1, '2025-01-05 08:00:00'),
('SKU-PHONE-002', '智能手机 Lite 64G', '入门 5G 机型', '手机数码', 'NovaTech', 1599.00, 980.00, 300, 178, 1, '2025-01-05 08:05:00'),
('SKU-NB-001', '轻薄笔记本 14寸', '16G 内存 / 512G SSD', '电脑办公', 'BookOne', 5299.00, 3900.00, 45, 1350, 1, '2025-01-06 09:00:00'),
('SKU-AUDIO-001', '无线降噪耳机', 'ANC 主动降噪，30h 续航', '影音电器', 'SoundMax', 899.00, 420.00, 200, 280, 1, '2025-01-08 10:00:00'),
('SKU-WATCH-001', '运动智能手表', '心率 / GPS / 游泳防水', '智能穿戴', 'FitRing', 799.00, 360.00, 150, 52, 1, '2025-01-09 11:00:00'),
('SKU-HOME-001', '空气炸锅 5L', '无油健康烹饪', '家用电器', 'HomeChef', 399.00, 210.00, 80, 4200, 1, '2025-01-12 12:00:00'),
('SKU-BOOK-001', 'SQL 实战指南（第3版）', '数据库设计与优化', '图书文娱', 'TechPress', 79.00, 35.00, 500, 520, 1, '2025-02-01 13:00:00'),
('SKU-OUT-001', '已下架测试商品', '仅用于演示 is_active=0', '其他', 'Demo', 1.00, 0.50, 0, 10, 0, '2025-02-10 14:00:00');

INSERT INTO orders (
  order_no, user_id, status, currency,
  subtotal_amount, shipping_fee, discount_amount, total_amount, items_json,
  receiver_name, receiver_phone, receiver_province, receiver_city, receiver_district, receiver_address,
  buyer_remark, shipped_at, completed_at, cancelled_at, cancel_reason, created_at
) VALUES
('ORD202503010001', 1, 'completed', 'CNY', 5198.00, 0, 200.00, 4998.00,
 '[{"product_id":1,"sku":"SKU-PHONE-001","name":"智能手机 Pro 128G","qty":1,"unit_price":4299.00},{"product_id":4,"sku":"SKU-AUDIO-001","name":"无线降噪耳机","qty":1,"unit_price":899.00}]',
 '张伟', '13800138001', '上海市', '上海市', '浦东新区', '张江高科园区科苑路88号', '请工作日配送', '2025-03-02 10:00:00', '2025-03-05 18:20:00', NULL, NULL, '2025-03-01 11:00:00'),

('ORD202503080002', 2, 'shipped', 'CNY', 5299.00, 15.00, 0.00, 5314.00,
 '[{"product_id":3,"sku":"SKU-NB-001","name":"轻薄笔记本 14寸","qty":1,"unit_price":5299.00}]',
 '李娜', '13800138002', '浙江省', '杭州市', '西湖区', '文三路259号昌地火炬大厦', NULL, '2025-03-09 09:30:00', NULL, NULL, NULL, '2025-03-08 15:22:00'),

('ORD202503100003', 1, 'paid', 'CNY', 1599.00, 10.00, 0.00, 1609.00,
 '[{"product_id":2,"sku":"SKU-PHONE-002","name":"智能手机 Lite 64G","qty":1,"unit_price":1599.00}]',
 '张伟', '13800138001', '上海市', '上海市', '浦东新区', '张江高科园区科苑路88号', NULL, NULL, NULL, NULL, NULL, '2025-03-10 20:05:00'),

('ORD202503120004', 5, 'cancelled', 'CNY', 399.00, 8.00, 0.00, 407.00,
 '[{"product_id":6,"sku":"SKU-HOME-001","name":"空气炸锅 5L","qty":1,"unit_price":399.00}]',
 '刘洋', '13700137001', '广东省', '深圳市', '南山区', '科技园南区深南大道9988号', NULL, NULL, NULL, '2025-03-12 21:00:00', '用户不想要了', '2025-03-12 19:40:00');

INSERT INTO payments (payment_no, order_id, user_id, channel, amount, currency, status, third_party_txn_id, paid_at, failure_code, failure_msg, created_at) VALUES
('PAY202503010001A', 1, 1, 'alipay', 4998.00, 'CNY', 'success', '2025030122001156789012345678', '2025-03-01 11:05:30', NULL, NULL, '2025-03-01 11:05:00'),
('PAY202503080002W', 2, 2, 'wechat', 5314.00, 'CNY', 'success', '4200001234202503081234567890', '2025-03-08 15:25:10', NULL, NULL, '2025-03-08 15:24:00'),
('PAY202503100003U', 3, 1, 'unionpay', 1609.00, 'CNY', 'pending', NULL, NULL, NULL, NULL, '2025-03-10 20:06:00');
