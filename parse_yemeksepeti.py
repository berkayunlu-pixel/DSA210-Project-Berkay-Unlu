import mailbox
import re
from email.header import decode_header
from email.utils import parsedate_to_datetime
from bs4 import BeautifulSoup
import pandas as pd

MBOX_PATH = "Yemeksepeti.mbox"
OUTPUT_CSV = "yemeksepeti_siparisler_temiz.csv"

def decode_mime_words(s):
    if not s:
        return ""
    decoded_fragments = decode_header(s)
    result = []
    for text, encoding in decoded_fragments:
        if isinstance(text, bytes):
            result.append(text.decode(encoding or "utf-8", errors="ignore"))
        else:
            result.append(text)
    return "".join(result)

def get_email_html_or_text(message):
    body = ""
    if message.is_multipart():
        for part in message.walk():
            content_type = part.get_content_type()
            content_disposition = str(part.get("Content-Disposition"))
            if content_type == "text/html" and "attachment" not in content_disposition:
                payload = part.get_payload(decode=True)
                if payload:
                    return payload.decode(part.get_content_charset() or "utf-8", errors="ignore")
            elif content_type == "text/plain" and "attachment" not in content_disposition and not body:
                payload = part.get_payload(decode=True)
                if payload:
                    body = payload.decode(part.get_content_charset() or "utf-8", errors="ignore")
    else:
        payload = message.get_payload(decode=True)
        if payload:
            body = payload.decode(message.get_content_charset() or "utf-8", errors="ignore")
    return body

def parse_yemeksepeti_mbox(mbox_path):
    mbox = mailbox.mbox(mbox_path)
    orders = []

    for message in mbox:
        subject = decode_mime_words(message["subject"])
        date_header = message["date"]
        
        if not any(k in subject.lower() for k in ["sipariş", "order", "onay", "alındı", "teslim"]):
            continue

        raw_html = get_email_html_or_text(message)
        soup = BeautifulSoup(raw_html, "html.parser")
        clean_text = " ".join(soup.get_text(separator=" ").split())

        # 1. Restoran Adı ("Satıcı: ... Sipariş zamanı:" arasından veya "Merhaba ..., ... siparişiniz" kalıbından)
        restaurant = None
        res_match = re.search(r"Satıcı:\s*(.*?)\s*(?:Sipariş zamanı:|Sipariş numarası:)", clean_text, re.IGNORECASE)
        if res_match:
            restaurant = res_match.group(1).strip()
        else:
            res_match_alt = re.search(r"Merhaba\s+[^,]+,\s*(.*?)\s+siparişiniz\s+için\s+teşekkürler", clean_text, re.IGNORECASE)
            if res_match_alt:
                restaurant = res_match_alt.group(1).strip()

        # 2. Sipariş Zamanı (Metin içindeki "26.01.2025 01:59:45" formatından veya e-posta başlığından)
        time_match = re.search(r"Sipariş zamanı:\s*(\d{2}\.\d{2}\.\d{4})\s+(\d{2}:\d{2}:\d{2})", clean_text)
        if time_match:
            dt = pd.to_datetime(f"{time_match.group(1)} {time_match.group(2)}", format="%d.%m.%Y %H:%M:%S")
            order_date = dt.strftime("%Y-%m-%d")
            order_time = dt.strftime("%H:%M:%S")
            day_of_week = dt.strftime("%A")
            hour = dt.hour
        else:
            try:
                dt = parsedate_to_datetime(date_header)
                order_date = dt.strftime("%Y-%m-%d")
                order_time = dt.strftime("%H:%M:%S")
                day_of_week = dt.strftime("%A")
                hour = dt.hour
            except Exception:
                order_date, order_time, day_of_week, hour = None, None, None, None

        # 3. Ödeme Yöntemi
        payment_method = None
        pay_match = re.search(r"Ödeme Yöntemi:\s*(.*?)\s*(?:Teslimat Bilgileri:|İsim:)", clean_text, re.IGNORECASE)
        if pay_match:
            payment_method = pay_match.group(1).strip()

        # 4. Sipariş Edilen Ürünler (Örn: "1 X Büyük Boy Pepperoni Pizza 349,90 TL")
        items = re.findall(r"(\d+\s*X\s*.*?)\s+\d+[.,]\d{2}\s*TL", clean_text)
        items_str = " | ".join([item.strip() for item in items]) if items else None

        # 5. Toplam Tutar
        total_amount = None
        amount_matches = re.findall(
            r"(?:Toplam|Ödenecek Tutar|Genel Toplam|Total)[^\d]{0,15}(\d+[.,]\d{2})\s*(?:TL|₺)?",
            clean_text,
            re.IGNORECASE
        )
        if amount_matches:
            total_amount = float(amount_matches[-1].replace(",", "."))
        else:
            all_prices = re.findall(r"(\d+[.,]\d{2})\s*(?:TL|₺)", clean_text)
            if all_prices:
                total_amount = max([float(p.replace(",", ".")) for p in all_prices])

        orders.append({
            "date": order_date,
            "time": order_time,
            "hour": hour,
            "day_of_week": day_of_week,
            "restaurant": restaurant,
            "items": items_str,
            "total_amount_tl": total_amount,
            "payment_method": payment_method
        })

    df = pd.DataFrame(orders)
    if not df.empty:
        # Kişisel veri sızıntısı olmaması için hiçbir adres/telefon bilgisi dahil edilmedi
        df = df.dropna(subset=["restaurant", "total_amount_tl"], how="all")
        df = df.sort_values(by=["date", "time"], ascending=[True, True]).reset_index(drop=True)
    return df

if __name__ == "__main__":
    df_orders = parse_yemeksepeti_mbox(MBOX_PATH)
    print(f"Toplam {len(df_orders)} sipariş başarıyla ayrıştırıldı!")
    print(df_orders[["date", "time", "restaurant", "items", "total_amount_tl"]].head(10))
    df_orders.to_csv(OUTPUT_CSV, index=False, encoding="utf-8-sig")