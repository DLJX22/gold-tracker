# filename: fetch_gold.py
import csv
import re
import sys

from playwright.sync_api import sync_playwright

# ===== 設定 =====
URL = "https://rate.bot.com.tw/gold/chart/day/TWD/1"
OUTPUT_FILE = "gold.csv"
TIMEOUT_MS = 30000


# ===== 開啟網頁，取回掛牌日期與表格內容 =====
def load_page():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            page = browser.new_page(locale="zh-TW", timezone_id="Asia/Taipei")
            response = page.goto(URL, timeout=TIMEOUT_MS)
            print("HTTP 狀態:", response.status)
            try:
                page.wait_for_selector("table td", timeout=TIMEOUT_MS)
            except Exception:
                # 抓不到表格時，印出頁面開頭以判斷是否被擋
                print("找不到表格，頁面標題:", page.title())
                print(page.inner_text("body")[:500])
                raise
            body = page.inner_text("body")
            rows = page.eval_on_selector_all(
                "table tr",
                "trs => trs.map(tr => [...tr.cells].map(c => c.innerText.trim()))",
            )
            return body, rows
        finally:
            browser.close()


# ===== 解析資料：日期、時間、本行買入、本行賣出 =====
def parse_data(body, rows):
    match = re.search(r"掛牌日期\D*(\d{4}/\d{2}/\d{2})", body)
    date = match.group(1) if match else ""
    records = []
    for cells in rows:
        # 欄位順序：時間、幣別、重量、買入、賣出
        if len(cells) >= 5 and re.fullmatch(r"\d{2}:\d{2}", cells[0]):
            records.append([date, cells[0], cells[3], cells[4]])
    return records


# ===== 顯示並存成 CSV =====
def save_data(records):
    header = ["掛牌日期", "時間", "本行買入", "本行賣出"]
    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(records)
    for row in [header] + records:
        print(",".join(row))


# ===== 主程式 =====
def main():
    records = parse_data(*load_page())
    if not records:
        sys.exit("沒有解析到任何資料")
    save_data(records)
    print(f"完成，共 {len(records)} 筆")


if __name__ == "__main__":
    main()
