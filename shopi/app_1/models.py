from django.db import models

# Create your models here.

class ShopiUser(models.Model):
    username = models.CharField(max_length=50, primary_key=True)
    email = models.EmailField(max_length=100, unique=True)
    password = models.CharField(max_length=255)

    class Meta:
        db_table = 'shopi_users'
        managed = False

    def __str__(self):
        return self.username