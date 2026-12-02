"""Send a welcome email to a newly registered user."""
import sys

from mailclient import MailClient

client = MailClient()


def send_welcome_email(email, name):
    result = client.send_email(
        to=email,
        subject="Welcome aboard!",
        body=f"Hi {name},\n\nThanks for signing up. We're glad you're here.\n",
    )
    print(f"Sent welcome email to {email} (id={result['id']})")
    return result


if __name__ == "__main__":
    email = sys.argv[1] if len(sys.argv) > 1 else "new.user@example.com"
    name = sys.argv[2] if len(sys.argv) > 2 else "there"
    send_welcome_email(email, name)
