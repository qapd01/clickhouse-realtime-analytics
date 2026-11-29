-- ShopFlow Dataset Setup (รันใน Lab 0 ด้วย `make setup`)
-- สร้างข้อมูลร้านค้าออนไลน์ด้วย SQL ล้วน ไม่ต้องโหลดไฟล์ และผลลัพธ์ตรงกันทุกเครื่อง
-- ช่วงเวลา events เป็น 30 วันย้อนหลังจากวันนี้ ทำให้ใช้สอนวันไหนก็ได้ (TTL ทำงานตรงเสมอ)

CREATE DATABASE IF NOT EXISTS shopflow;

-- 1) ตารางสินค้า (50,000 รายการ)
DROP TABLE IF EXISTS shopflow.dim_products;
CREATE TABLE shopflow.dim_products
(
    product_id UInt32,
    category   LowCardinality(String),
    brand      LowCardinality(String),
    list_price Decimal(10, 2)
)
ENGINE = MergeTree
ORDER BY product_id;

INSERT INTO shopflow.dim_products
SELECT
    number + 1,
    arrayElement(['electronics', 'fashion', 'home', 'beauty', 'sports', 'toys', 'grocery', 'books'], number % 8 + 1),
    concat('brand_', toString(number % 200)),
    toDecimal64(100 + (cityHash64(number) % 90000) / 100, 2)
FROM numbers(50000);

-- 2) ตารางผู้ใช้ (1,000,000 คน · TH 40%)
DROP TABLE IF EXISTS shopflow.dim_users;
CREATE TABLE shopflow.dim_users
(
    user_id     UInt32,
    signup_date Date,
    country     LowCardinality(String),
    segment     LowCardinality(String)
)
ENGINE = MergeTree
ORDER BY user_id;

INSERT INTO shopflow.dim_users
SELECT
    number + 1,
    today() - 600 + (cityHash64(number, 1) % 600),
    arrayElement(['TH', 'TH', 'TH', 'TH', 'SG', 'MY', 'VN', 'ID', 'JP', 'US'], cityHash64(number, 2) % 10 + 1),
    arrayElement(['new', 'regular', 'vip'], cityHash64(number, 3) % 3 + 1)
FROM numbers(1000000);

-- 3) View สร้าง clickstream (แก้เลข 10000000 เพื่อปรับขนาด เช่น 1000000 สำหรับเครื่องเล็ก หรือ 100000000 สำหรับเครื่องใหญ่)
CREATE OR REPLACE VIEW shopflow.gen_events AS
SELECT
    toStartOfDay(now()) - INTERVAL 30 DAY + toIntervalSecond(cityHash64(number, 1) % 2592000) AS event_time,
    (cityHash64(number, 2) % 1000000) + 1 AS user_id,
    (cityHash64(number, 3) % 50000) + 1 AS product_id,
    multiIf(r < 70, 'page_view', r < 88, 'click', r < 96, 'add_to_cart', r < 99, 'checkout_start', 'purchase') AS event_type,
    arrayElement(['mobile', 'desktop', 'tablet'], cityHash64(number, 5) % 3 + 1) AS device,
    arrayElement(['TH', 'TH', 'TH', 'TH', 'SG', 'MY', 'VN', 'ID', 'JP', 'US'], cityHash64(number, 6) % 10 + 1) AS country,
    if(event_type = 'purchase', toDecimal64(50 + (product_id % 950), 2), toDecimal64(0, 2)) AS amount
FROM (
    SELECT number, cityHash64(number, 4) % 100 AS r
    FROM numbers(10000000)
);

-- จุดตรวจ Lab 0: ควรได้ dim_products = 50,000 / dim_users = 1,000,000 / gen_events = 10,000,000
SELECT 'dim_products' AS table_name, count() AS rows FROM shopflow.dim_products
UNION ALL
SELECT 'dim_users', count() FROM shopflow.dim_users
UNION ALL
SELECT 'gen_events (view)', count() FROM shopflow.gen_events;
