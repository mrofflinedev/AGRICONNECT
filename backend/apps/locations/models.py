from django.db import models


class County(models.Model):
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=3, unique=True)
    region = models.CharField(max_length=100)

    class Meta:
        verbose_name_plural = "Counties"
        ordering = ['code']

    def __str__(self):
        return f"{self.code} - {self.name}"


class SubCounty(models.Model):
    name = models.CharField(max_length=100)
    county = models.ForeignKey(County, on_delete=models.CASCADE, related_name='subcounties')

    class Meta:
        verbose_name_plural = "Sub-Counties"
        unique_together = ('name', 'county')
        ordering = ['name']

    def __str__(self):
        return f"{self.name}, {self.county.name}"


class Ward(models.Model):
    name = models.CharField(max_length=100)
    sub_county = models.ForeignKey(SubCounty, on_delete=models.CASCADE, related_name='wards')

    class Meta:
        unique_together = ('name', 'sub_county')
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.sub_county.name})"


class MarketCenter(models.Model):
    DAY_CHOICES = [
        ('MON', 'Monday'),
        ('TUE', 'Tuesday'),
        ('WED', 'Wednesday'),
        ('THU', 'Thursday'),
        ('FRI', 'Friday'),
        ('SAT', 'Saturday'),
        ('SUN', 'Sunday'),
        ('DAILY', 'Daily Market'),
    ]

    name = models.CharField(max_length=100)
    sub_county = models.ForeignKey(SubCounty, on_delete=models.CASCADE, related_name='market_centers')
    ward = models.ForeignKey(Ward, on_delete=models.SET_NULL, related_name='market_centers', blank=True, null=True)
    primary_market_day = models.CharField(max_length=10, choices=DAY_CHOICES, default='DAILY')
    secondary_market_day = models.CharField(max_length=10, choices=DAY_CHOICES, blank=True, null=True)

    class Meta:
        unique_together = ('name', 'sub_county')
        ordering = ['name']

    def __str__(self):
        return f"{self.name} - {self.sub_county.name}"
