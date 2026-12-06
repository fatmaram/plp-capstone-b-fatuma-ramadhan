-- 1. How do acquisition channels compare on month-one retention? All signups are the denominator.
WITH next_month_users AS (
    SELECT DISTINCT t.user_key
    FROM transactions t JOIN users u USING (user_key)
    WHERE strftime('%Y-%m', t.txn_date) = strftime('%Y-%m', date(u.signup_date, 'start of month', '+1 month'))
)
SELECT u.channel, COUNT(*) AS signups, COUNT(r.user_key) AS month_1_active,
       1.0 * COUNT(r.user_key) / COUNT(*) AS retention
FROM users u LEFT JOIN next_month_users r USING (user_key)
GROUP BY u.channel ORDER BY retention DESC;

-- 2. How did activity and transaction value change by calendar month?
WITH monthly AS (
    SELECT substr(txn_date, 1, 7) AS month, COUNT(DISTINCT user_key) AS active_users,
           COUNT(*) AS transactions, SUM(amount) AS value_kes
    FROM transactions GROUP BY month
)
SELECT *, LAG(active_users) OVER (ORDER BY month) AS previous_active_users
FROM monthly ORDER BY month;

-- 3. Which county and product combinations reached at least 100 transacting users?
SELECT u.county, t.product, COUNT(DISTINCT t.user_key) AS users, SUM(t.amount) AS value_kes
FROM transactions t JOIN users u USING (user_key)
GROUP BY u.county, t.product HAVING COUNT(DISTINCT t.user_key) >= 100
ORDER BY value_kes DESC;

-- 4. What share of customers activates within 30 days of signup?
WITH first_tx AS (SELECT user_key, MIN(txn_date) AS first_date FROM transactions GROUP BY user_key)
SELECT u.channel, COUNT(*) AS mature_signups,
       SUM(CASE WHEN julianday(f.first_date) - julianday(u.signup_date) BETWEEN 0 AND 29 THEN 1 ELSE 0 END) AS activated
FROM users u LEFT JOIN first_tx f USING (user_key)
WHERE date(u.signup_date, '+29 days') <= '2026-08-31'
GROUP BY u.channel ORDER BY u.channel;

-- 5. Which products account for the most transaction value?
SELECT product, COUNT(*) AS transactions, SUM(amount) AS value_kes, AVG(amount) AS avg_value_kes
FROM transactions GROUP BY product ORDER BY value_kes DESC;

-- 6. How does transaction value vary by signup channel?
SELECT u.channel, COUNT(DISTINCT t.user_key) AS transacting_users, SUM(t.amount) AS value_kes
FROM users u JOIN transactions t USING (user_key)
GROUP BY u.channel ORDER BY value_kes DESC;

