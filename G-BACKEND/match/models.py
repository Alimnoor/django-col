from django.db import models

# models.py
from django.db import models
from django.conf import settings

User = settings.AUTH_USER_MODEL

class SwipeAction(models.Model):
    ACTION_CHOICES = [ 
        ('LIKE', 'Like'),
        ('SUPER_LIKE', 'Super Like'),
    ]
    
    swiper = models.ForeignKey(User, on_delete=models.CASCADE, related_name='swipes_made')
    swiped_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='swipes_received')
    action = models.CharField(max_length=10, choices=ACTION_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['swiper', 'swiped_user']
        indexes = [
            models.Index(fields=['swiper', 'created_at']),
            models.Index(fields=['swiped_user', 'created_at']),
        ]
    
    def __str__(self):
        return f"{self.swiper} → {self.swiped_user} ({self.action})"


class Match(models.Model):
    user1 = models.ForeignKey(User, on_delete=models.CASCADE, related_name='matches_as_user1')
    user2 = models.ForeignKey(User, on_delete=models.CASCADE, related_name='matches_as_user2')
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ('user1', 'user2')

    def __str__(self):
        return f"Match: {self.user1} ❤️ {self.user2}"

