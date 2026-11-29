# M9 — Managing Data: TTL, Backup, Schema Evolution

**Session:** Day 2 · 11:15–11:45 (30 นาที) + Lab 7 (take-home)
**รูปแบบ:** talk + demo (tiered storage เป็น demo)

## Objective (วัดผลได้)
ตั้ง TTL และอธิบายผลต่อ part lifecycle ได้ (tiered storage เป็น demo, backup เชิงลึกเป็น reading)

## Prerequisite
M1 (part lifecycle), M2 (partition)

## เนื้อหา

1. **TTL — 3 แบบ**
   - `TTL ts + INTERVAL 30 DAY DELETE` — ลบข้อมูลเก่า
   - `TTL ts + INTERVAL 7 DAY TO DISK 'cold'` / `TO VOLUME 's3'` — ย้าย tier
   - `TTL ts + INTERVAL 1 DAY GROUP BY ... SET ...` — rollup ข้อมูลเก่าเป็น aggregate
   - การทำงานผูกกับ merge — ไม่ลบทันทีที่ครบกำหนด
   - **Production Essential:** ตั้ง **`ttl_only_drop_parts = 1`** คู่กับการออกแบบ `PARTITION BY` ให้สอดคล้องกับ TTL ไม่งั้น TTL จะกลายเป็นการ rewrite part ที่แพงมาก
2. **Tiered storage**
   - `storage_configuration` ใน config.xml: disk local → S3/MinIO
   - `move_factor` ควบคุมว่าเมื่อดิสก์เต็มแค่ไหนถึงย้าย
   - **Production Warning:** **ห้ามตั้ง S3 Object Lifecycle / Expiration rule** บน data bucket หลักของ ClickHouse (จะทำให้ metadata กับไฟล์จริงพัง) และระวัง query บน cold tier ช้ากว่ามาก
3. **Partition management**
   - `ALTER TABLE ... DROP PARTITION '202601'` — เร็วที่สุดสำหรับลบเป็นช่วง
   - `DETACH`/`ATTACH PARTITION` สำหรับย้ายข้อมูล
   - `FREEZE` สำหรับ snapshot แบบ zero-copy
4. **Backup / Restore**
   - native `BACKUP TABLE ... TO Disk('backups','x.zip')` (ตั้งแต่ 22.8; บน local disk ใช้ `.zip` ได้ แต่บน **S3 ใน `26.8` ปฏิเสธ `.zip`/`.zipx`** ให้ใช้ directory prefix หรือ `.tar.gz` แทน)
   - `BACKUP DATABASE ... TO S3(...)` สำหรับ offsite — **ควรใช้ Named Collection** เก็บ S3 credentials เพื่อไม่ให้ secret รั่วลง `system.query_log`
   - incremental backup ผ่าน `base_backup` (**ห้ามลบ Full Base Backup ก่อน incremental chain ทั้งชุดหมดอายุ**)
   - ทางเลือก: clickhouse-backup (เครื่องมือภายนอก) สำหรับ schedule
5. **Schema evolution**
   - `ALTER TABLE ... ADD COLUMN` — เร็ว, metadata only (default value ถูกคำนวณตอนอ่าน)
   - `MODIFY COLUMN` เปลี่ยน type — ต้องแปลงข้อมูล, แพง
   - `RENAME`/`DROP COLUMN` — ระวัง dependency กับ MV
   - ควรทำผ่าน migration tool (golang-migrate, dbt, Liquibase) ไม่ใช่ manual

## Lab 7 (homework)
1. ตั้ง TTL DELETE + TTL TO VOLUME (MinIO)
2. `BACKUP TABLE` แล้ว restore ลงตารางใหม่
3. `ADD COLUMN` บนตารางใหญ่ → วัดเวลาที่ใช้

## Misconceptions
- TTL ลบทันทีเมื่อครบกำหนด — รอ merge
- BACKUP ทำได้แค่ทั้ง cluster — ทำราย table/database ได้
- ADD COLUMN แพงเหมือน RDBMS — metadata only
- tiered storage ทำให้ query เร็วขึ้น — ช้าลง แลกกับต้นทุน

## สื่อที่ต้องเตรียม
- config.xml ตัวอย่าง storage_configuration + MinIO compose
- สคริปต์ backup/restore
- สไลด์ part lifecycle + TTL

## ถ้าเวลาขาด
สอน TTL DELETE + DROP PARTITION พอ, ยก tiered storage ไป reading
