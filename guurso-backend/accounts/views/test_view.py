from accounts.tasks import test_task

# Schedule periodic cleanup of expired OTPs

def test_cleanup_expired_otps(request):
   return test_task.delay()

