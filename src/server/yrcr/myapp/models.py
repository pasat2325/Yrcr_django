from django.db import models

class exhibition_db(models.Model):
    title = models.CharField(max_length=100,primary_key=True)
    new_date = models.CharField(max_length=100,null=True,blank=True)
    place = models.CharField(max_length=100,null=True,blank=True)
    
    def __str__(self):          # 데이터조회시 title을 보여줌.
        return self.title   
# Create your models here.
