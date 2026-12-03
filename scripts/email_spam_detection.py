from groq import Groq
from email_fetcher import body

client = Groq(api_key="YOUR_API_KEY")

def is_spam_email(email_content):
    response = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {
                "role": "system",
                "content": "Determine whether the email is spam. Reply only with True or False."
            },
            {
                "role": "user",
                "content": email_content
            }
        ],
        temperature=0
    )

    result = response.choices[0].message.content.strip()

    if result == "True":
        return True
    else:
        return False


email_content = body

if is_spam_email(email_content):
    print("The email is detected as spam.")
else:
    print("The email is not detected as spam.")