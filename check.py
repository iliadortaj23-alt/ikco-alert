
import os
import json
import time
import requests

BOT_TOKEN = os.environ["BOT_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]
API_KEY = os.environ["IKCO_API_KEY"]

API_URL = "https://wsapi.ikco.ir/2912/api/circular/getall"

KNOWN_FILE = "known_circulars.json"
STATUS_FILE = "last_status.txt"

HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Accept": "application/json, text/plain, */*",
    "apikey": API_KEY,
    "clientid": "3140",
    "Origin": "https://customer.ikco.ir",
    "Referer": "https://customer.ikco.ir/"
}


def send_message(message):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

    response = requests.post(
        url,
        data={"chat_id": CHAT_ID, "text": message},
        timeout=20
    )
    response.raise_for_status()



def get_circulars():
    response = requests.get(
        API_URL,
        headers=HEADERS,
        timeout=30
    )

    if response.status_code != 200:
        raise Exception(
            f"HTTP Status: {response.status_code}\n"
            f"Server Response: {response.text[:1500]}"
        )

    result = response.json()

    if not result.get("succeeded"):
        raise Exception(f"API Error: {result}")

    data = result.get("data")

    if not isinstance(data, list):
        raise Exception("Invalid API response: data is not a list")

    return data



def main():
    try:
        circulars = get_circulars()

        current = {}

        for item in circulars:
            number = str(item.get("goyaNo", "")).strip()

            if number:
                current[number] = item

        if not current:
            raise Exception("No circulars found in API response")

        if os.path.exists(KNOWN_FILE):
            with open(KNOWN_FILE, "r", encoding="utf-8") as f:
                known = json.load(f)

            new_numbers = set(current) - set(known)

            for number in sorted(new_numbers):
                item = current[number]

                message = (
                    "🚗 بخشنامه جدید ایران خودرو!\n\n"
                    f"🔢 شماره: {number}\n"
                    f"📝 توضیحات: {item.get('explain', '-')}\n"
                    f"🏷 نوع فروش: {item.get('saleTypeGroupDesc', '-')}\n"
                    f"📅 تاریخ: {item.get('previewDate', '-')}\n\n"
                    "🔗 مشاهده بخشنامه‌ها:\n"
                    "https://customer.ikco.ir/circular/"
                )

                send_message(message)

                print(f"New circular sent: {number}")

        else:
            print("First run: saving existing circulars as baseline.")

        with open(KNOWN_FILE, "w", encoding="utf-8") as f:
            json.dump(current, f, ensure_ascii=False, indent=2)

        now = time.time()
        last_status = 0

        if os.path.exists(STATUS_FILE):
            with open(STATUS_FILE, "r") as f:
                last_status = float(f.read().strip())

        if now - last_status >= 1800:
            send_message(
                "🤖 ربات پایش ایران خودرو فعال است.\n\n"
                f"✅ بررسی موفق بود.\n"
                f"📋 تعداد بخشنامه‌های بررسی‌شده: {len(current)}\n"
                "🟢 بخشنامه جدیدی پیدا نشد."
            )

            with open(STATUS_FILE, "w") as f:
                f.write(str(now))

        print(f"Successfully checked {len(current)} circulars.")

    except Exception as e:
        print(f"ERROR: {e}")

        send_message(
            "⚠️ خطا در بررسی بخشنامه‌های ایران خودرو:\n\n"
            f"{str(e)[:3000]}"
        )


if __name__ == "__main__":
    main()
