INSERT INTO users (name, email, password_hash, role, status) VALUES
('林庭安', 'client@consultlink.demo', '186474c1f2c2f735a54c2cf82ee8e87f2a5cd30940e280029363fecedfc5328c', 'client', 'active'),
('周若涵', 'strategy@consultlink.demo', '30560cc30cc0abcecd47bacf18b50ea2c5123664907e575483d605c174ca12dd', 'consultant', 'active'),
('許柏宇', 'finance@consultlink.demo', '30560cc30cc0abcecd47bacf18b50ea2c5123664907e575483d605c174ca12dd', 'consultant', 'active'),
('陳以琳', 'marketing@consultlink.demo', '30560cc30cc0abcecd47bacf18b50ea2c5123664907e575483d605c174ca12dd', 'consultant', 'active'),
('黃子睿', 'tech@consultlink.demo', '30560cc30cc0abcecd47bacf18b50ea2c5123664907e575483d605c174ca12dd', 'consultant', 'active'),
('平台管理員', 'admin@consultlink.demo', '240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9', 'admin', 'active');

INSERT INTO consultants
(user_id, title, category, expertise, bio, hourly_rate, rating, completed_cases, approval_status)
VALUES
(2, '新創策略與商業模式顧問', '商業策略', '募資簡報,商業模式,市場定位,B2B業務', '曾協助 30+ 新創重整產品定位與募資敘事，擅長把模糊構想轉成可執行成長路線。', 2600, 4.9, 42, 'approved'),
(3, '中小企業財務健檢顧問', '財務規劃', '現金流,成本控管,預算制度,財務報表', '專注餐飲與生活服務業財務流程，能快速找出利潤流失點並建立月報制度。', 2200, 4.8, 36, 'approved'),
(4, '品牌行銷與社群成長顧問', '行銷品牌', '品牌定位,社群內容,廣告投放,會員經營', '協助品牌打造內容節奏與轉換漏斗，適合想提高曝光與回購率的團隊。', 2000, 4.7, 51, 'approved'),
(5, '數位轉型與系統導入顧問', '數位轉型', 'CRM導入,自動化流程,資料儀表板,AI工具導入', '擅長用低程式碼與 AI 工具替公司建立內部營運系統，降低重複行政成本。', 2800, 4.9, 28, 'approved');

INSERT INTO bookings
(client_id, consultant_id, topic, meeting_type, scheduled_at, duration_minutes, amount, payment_status, booking_status)
VALUES
(1, 1, '咖啡品牌展店前的商業模式檢查', 'video', '2026-06-28 14:00', 90, 3900, 'paid', 'confirmed'),
(1, 3, 'IG內容策略與會員回購規劃', 'video', '2026-06-30 10:30', 60, 2000, 'paid', 'pending'),
(1, 4, '用AI工具整理客服與預約流程', 'onsite', '2026-07-02 15:00', 120, 5600, 'unpaid', 'pending');

INSERT INTO reviews (booking_id, rating, comment) VALUES
(1, 5, '顧問很快抓到問題，提供的行動清單非常具體。');

INSERT INTO email_jobs (recipient_email, subject, body, scheduled_for, status) VALUES
('client@consultlink.demo', '預約提醒：明天下午 2 點策略諮詢', '系統將於諮詢前 24 小時自動寄出提醒。', '2026-06-27 14:00', 'queued'),
('strategy@consultlink.demo', '新預約通知', '您收到一筆新的顧問預約，請至後台確認。', '2026-06-26 18:00', 'sent');

INSERT INTO system_logs (actor, action, detail) VALUES
('admin@consultlink.demo', 'seed_database', '建立期末專題展示用 SQL 初始資料'),
('system', 'email_scheduler', '排程寄送預約提醒與顧問通知');
