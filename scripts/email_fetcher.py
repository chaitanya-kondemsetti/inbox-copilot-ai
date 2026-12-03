import imaplib
import email
from bs4 import BeautifulSoup

EMAIL = "YOUR_EMAIL"
APP_PASSWORD = "YOUR_APP_PASSWORD"

mail = imaplib.IMAP4_SSL("imap.gmail.com")
mail.login(EMAIL, APP_PASSWORD)

mail.select("inbox") #[Gmail]/Spam

_, messages = mail.search(None, "UNSEEN")


# print(messages)
    

latest_email_id = messages[0].split()[-1]

#print(latest_email_id)

_, msg_data = mail.fetch(latest_email_id, "(RFC822)")

#print(msg_data)

raw_email = msg_data[0][1]

#print(raw_email)

msg = email.message_from_bytes(raw_email)

#print(msg)

body = ""

for part in msg.walk():

    if part.get_content_type() == "text/plain":
        body = part.get_payload(decode=True).decode(errors="ignore")
        break

    elif part.get_content_type() == "text/html":
        html = part.get_payload(decode=True).decode(errors="ignore")

        soup = BeautifulSoup(html, "html.parser")
        body = soup.get_text(separator=" ",strip=True)
        break

mail.close()
mail.logout()
