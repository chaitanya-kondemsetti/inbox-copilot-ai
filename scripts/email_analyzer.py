from email_fetcher import body
from groq import Groq

client=Groq(api_key="YOUR_API_KEY")



message = [
    {
        "role":"system",
        "content":"You are an email analyzer just summarize the email content in one sentence. Reply only with the summary."
    },
    {
        "role":"user",
        "content":body
    }
]
response = client.chat.completions.create(
    model="openai/gpt-oss-120b",
    messages=message,
    temperature=0.5,
)
summary = response.choices[0].message.content.strip()

print("Email Summary:", summary)