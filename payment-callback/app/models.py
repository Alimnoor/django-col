from django.db import models


class WebhookLog(models.Model):
	"""Stores incoming webhook payloads for testing and inspection."""
	received_at = models.DateTimeField(auto_now_add=True)
	payload = models.JSONField()
	headers = models.JSONField(null=True, blank=True)
	remote_addr = models.CharField(max_length=64, null=True, blank=True)

	def __str__(self) -> str:  # pragma: no cover - simple representation
		return f"WebhookLog {self.id} @ {self.received_at.isoformat()}"
