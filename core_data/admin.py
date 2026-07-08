from django.contrib import admin
from django.contrib.gis.admin import GISModelAdmin
from .models import (
    Barangay, UserAccount, Farmer, FarmerAddress, Farm,
    GeospatialData, Crop, SeasonalCropRecord, AllocationRecord,
    SpatialAnalysis, ActivityLog,
)

admin.site.register(Barangay)
admin.site.register(UserAccount)
admin.site.register(Farmer)
admin.site.register(FarmerAddress)
admin.site.register(Farm, GISModelAdmin)         # GISModelAdmin shows a map widget for picking GPS points
admin.site.register(GeospatialData, GISModelAdmin)
admin.site.register(Crop)
admin.site.register(SeasonalCropRecord)
admin.site.register(AllocationRecord)
admin.site.register(SpatialAnalysis)
admin.site.register(ActivityLog)