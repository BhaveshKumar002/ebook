"""Custom email backend that saves emails to database instead of sending them"""
from django.core.mail.backends.base import BaseEmailBackend
from users.models import FakeEmail

class DatabaseEmailBackend(BaseEmailBackend):
    """Store emails in database for fake Gmail inbox"""
    
    def send_messages(self, email_messages):
        """Save email messages to database"""
        num_sent = 0
        for message in email_messages:
            try:
                FakeEmail.objects.create(
                    to_email=', '.join(message.to),
                    subject=message.subject,
                    body=message.body,
                    html_body=message.alternatives[0][0] if message.alternatives else ''
                )
                num_sent += 1
            except Exception as e:
                if not self.fail_silently:
                    raise
        return num_sent
