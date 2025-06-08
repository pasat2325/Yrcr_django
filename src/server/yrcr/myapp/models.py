from django.db import models

class exhibition_db(models.Model):
    title = models.CharField(max_length=100,primary_key=True)
    new_date = models.CharField(max_length=100,null=True,blank=True)
    place = models.CharField(max_length=100,null=True,blank=True)
    img_url= models.URLField(max_length=100,null=True,blank=True)
    description=models.URLField(max_length=100,null=True,blank=True)
    
    def __str__(self):          # 데이터조회시 title을 보여줌.
        return self.title   
# Create your models here.

class tour_db(models.Model):
    ID = models.CharField(max_length=100,primary_key=True)
    place_name = models.CharField(max_length=100,null=True,blank=True)
    place_category = models.CharField(max_length=100,null=True,blank=True)
    location1 = models.CharField(max_length=100,null=True,blank=True)
    location2 = models.CharField(max_length=100,null=True,blank=True)
    location3 = models.CharField(max_length=100,null=True,blank=True)
    road1 = models.CharField(max_length=100,null=True,blank=True)
    road2 = models.CharField(max_length=100,null=True,blank=True)
    latitude = models.FloatField(null=True,blank=True)
    longtitude = models.FloatField(null=True,blank=True)
    InOut= models.CharField(max_length=100,null=True,blank=True)
    
    def __str__(self):          # 데이터조회시 title을 보여줌.
        return self.place_name