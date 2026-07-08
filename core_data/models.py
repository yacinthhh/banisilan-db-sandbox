"""
Database models for the Banisilan Farm Mapping and Seasonal Crop
Monitoring System.

Each class below represents one table in the database. A table is
just a structured list, where each column is a "field" and each row is one record
(one farmer, one farm, one crop entry, and so on).

"""

from django.contrib.gis.db import models
from django.contrib.auth.models import AbstractUser


class Barangay(models.Model):
    """
    One of the 20 barangays in Banisilan.

    This is a reference table — almost every other table points back
    to a Barangay, so we can group farmers, farms, and reports by
    location.
    """
    barangay_id = models.AutoField(primary_key=True)
    barangay_name = models.CharField(max_length=100, unique=True)
    municipality = models.CharField(max_length=100, default='Banisilan')
    province = models.CharField(max_length=100, default='Cotabato')
    zipcode = models.CharField(max_length=10, blank=True, null=True)

    def __str__(self):
        # This controls how a Barangay shows up when printed or
        # displayed in the Django admin site.
        return self.barangay_name


class UserAccount(AbstractUser):
    """
    A login account for someone who uses the system.

    This replaces Django's default "User" model so we can add our
    own fields, like which role a person has (Administrator, MAO
    Staff, BAT, or Public Viewer) and which barangay a BAT user is
    restricted to.

    AbstractUser already gives us username, password (safely
    encrypted), email, first/last name, and login history for free.
    """

    class Role(models.TextChoices):
        # TextChoices just means: only these exact values are allowed
        # in the "role" field below, so nobody can type in a typo.
        ADMIN = 'ADMIN', 'Administrator'
        MAO_STAFF = 'MAO_STAFF', 'MAO Staff'
        BAT = 'BAT', 'Barangay Agricultural Technician'
        VIEWER = 'VIEWER', 'Public Viewer'

    class Status(models.TextChoices):
        ACTIVE = 'ACTIVE', 'Active'
        INACTIVE = 'INACTIVE', 'Inactive'

    full_name = models.CharField(max_length=150, blank=True)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.MAO_STAFF)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)

    # Only meaningful for BAT accounts — locks that user to seeing
    # and editing data for just one barangay.
    assigned_barangay = models.ForeignKey(
        Barangay, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='assigned_users',
        help_text='Required for BAT role; restricts data access to this barangay.'
    )
    created_at = models.DateTimeField(auto_now_add=True)  # set once, automatically, when the account is created

    def __str__(self):
        return f'{self.username} ({self.role})'


class Farmer(models.Model):
    """
    A registered farmer in Banisilan.

    This is the farmer's personal and background information —
    separate from where their farm is located (see the Farm model)
    or what they're currently planting (see SeasonalCropRecord).
    """

    class FarmerType(models.TextChoices):
        OWNER = 'OWNER', 'Owner'
        TENANT = 'TENANT', 'Tenant'
        LEASEHOLDER = 'LEASEHOLDER', 'Leaseholder'

    class CivilStatus(models.TextChoices):
        SINGLE = 'SINGLE', 'Single'
        MARRIED = 'MARRIED', 'Married'
        WIDOWED = 'WIDOWED', 'Widowed'
        SEPARATED = 'SEPARATED', 'Separated'

    class Sex(models.TextChoices):
        MALE = 'M', 'Male'
        FEMALE = 'F', 'Female'

    farmer_id = models.AutoField(primary_key=True)

    # Which staff member typed this record into the system —
    # used for accountability (who to ask if something looks wrong).
    user = models.ForeignKey(
        UserAccount, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='registered_farmers',
        help_text='MAO staff or admin who registered this record.'
    )
    barangay = models.ForeignKey(Barangay, on_delete=models.PROTECT, related_name='farmers')

    # RSBSA = Registry System for Basic Sectors in Agriculture.
    # This is the farmer's official ID number in the national database.
    rsbsa_no = models.CharField(max_length=30, unique=True, blank=True, null=True)

    surname = models.CharField(max_length=100)
    first_name = models.CharField(max_length=100)
    middle_name = models.CharField(max_length=100, blank=True)
    extension_name = models.CharField(max_length=10, blank=True)  # e.g. Jr., Sr., III
    sex = models.CharField(max_length=1, choices=Sex.choices)
    birth_date = models.DateField(null=True, blank=True)
    birth_place = models.CharField(max_length=150, blank=True)
    mobile_number = models.CharField(max_length=20, blank=True)
    mother_maiden_name = models.CharField(max_length=150, blank=True)
    civil_status = models.CharField(max_length=20, choices=CivilStatus.choices, blank=True)
    religion = models.CharField(max_length=100, blank=True)
    education_level = models.CharField(max_length=100, blank=True)
    farmer_type = models.CharField(max_length=20, choices=FarmerType.choices)

    # PWD = Person With Disability.
    pwd_status = models.BooleanField(default=False)

    # 4Ps = Pantawid Pamilyang Pilipino Program, a government cash
    # assistance program for low-income families.
    beneficiary_4ps = models.BooleanField(default=False)

    # ICCIP = Indigenous Cultural Communities / Indigenous Peoples.
    iccip_member = models.BooleanField(default=False)

    id_type = models.CharField(max_length=50, blank=True)      # e.g. "National ID", "Voter's ID"
    id_number = models.CharField(max_length=50, blank=True)
    organization_name = models.CharField(max_length=150, blank=True)  # e.g. a farmers' cooperative
    organization_role = models.CharField(max_length=100, blank=True)
    date_registered = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.surname}, {self.first_name}'


class FarmerAddress(models.Model):
    """
    A mailing/residential address for a farmer.

    One farmer can have more than one address on file (for example,
    their home address and a separate address for where the farm is
    located), so this is kept as its own table instead of being
    squeezed into the Farmer table.
    """

    class AddressType(models.TextChoices):
        PERMANENT = 'PERMANENT', 'Permanent'
        FARM = 'FARM', 'Farm Address'

    address_id = models.AutoField(primary_key=True)
    farmer = models.ForeignKey(Farmer, on_delete=models.CASCADE, related_name='addresses')
    address_type = models.CharField(max_length=20, choices=AddressType.choices)
    house_no = models.CharField(max_length=50, blank=True)
    street_sitio = models.CharField(max_length=150, blank=True)  # sitio = a small neighborhood within a barangay
    barangay = models.CharField(max_length=100, blank=True)      # plain text here, in case the address is outside Banisilan
    city_municipality = models.CharField(max_length=100, blank=True)
    province = models.CharField(max_length=100, blank=True)
    region = models.CharField(max_length=100, blank=True)

    def __str__(self):
        return f'{self.address_type} address for {self.farmer}'


class Farm(models.Model):
    """
    A piece of farmland owned or worked by a farmer.

    One farmer can have more than one farm, which is why "Farm" is
    its own table linked back to Farmer, instead of being combined
    into one big table.
    """

    class OwnershipType(models.TextChoices):
        OWNED = 'OWNED', 'Owned'
        TENANTED = 'TENANTED', 'Tenanted'
        LEASED = 'LEASED', 'Leased'

    class VerificationStatus(models.TextChoices):
        # Tracks how confident we are that this farm record is accurate.
        PENDING = 'PENDING', 'Pending'                # not yet checked
        VERIFIED = 'VERIFIED', 'Verified'              # confirmed correct
        FIELD_CHECKED = 'FIELD_CHECKED', 'Field-Checked'  # someone visited in person
        REJECTED = 'REJECTED', 'Rejected'              # found to be wrong/invalid

    farm_id = models.AutoField(primary_key=True)
    farmer = models.ForeignKey(Farmer, on_delete=models.CASCADE, related_name='farms')
    barangay = models.ForeignKey(Barangay, on_delete=models.PROTECT, related_name='farms')

    farm_name = models.CharField(max_length=150, blank=True)
    farm_location = models.CharField(max_length=255, blank=True)  # short text description, e.g. "near the river"
    total_area = models.DecimalField(max_digits=8, decimal_places=4, help_text='Area in hectares')
    farm_type = models.CharField(max_length=100, blank=True)  # e.g. "Rice field", "Mixed crop"
    ownership_type = models.CharField(max_length=20, choices=OwnershipType.choices)
    ownership_document = models.CharField(max_length=150, blank=True)  # e.g. title number, if any
    land_owner_name = models.CharField(max_length=150, blank=True)     # filled in only if the farmer is a tenant/leaseholder
    land_owner_rsbsa_no = models.CharField(max_length=30, blank=True)
    ancestral_domain = models.BooleanField(default=False)  # is this land part of a recognized ancestral domain?
    agrarian_reform_beneficiary = models.BooleanField(default=False)  # received land through agrarian reform?
    rotational_tiller = models.BooleanField(default=False)  # farmer takes turns working this land with others?
    verification_status = models.CharField(max_length=20, choices=VerificationStatus.choices, default=VerificationStatus.PENDING)
    remarks = models.TextField(blank=True)

    # Which staff member registered this farm — used for accountability.
    registered_by = models.ForeignKey(
        UserAccount, on_delete=models.SET_NULL, null=True, blank=True, related_name='registered_farms'
    )
    created_at = models.DateTimeField(auto_now_add=True)  # set once, when first created
    updated_at = models.DateTimeField(auto_now=True)       # updates automatically every time the record is saved

    def __str__(self):
        return self.farm_name or f'Farm #{self.farm_id}'


class GeospatialData(models.Model):
    """
    Map/location information — either a single point (a farm's GPS
    location) or a shape (a barangay's boundary).

    Keeping this separate from Farm and Barangay means both kinds of
    locations can be stored and drawn on the map using the same
    table and the same code.
    """

    class GeometryType(models.TextChoices):
        POINT = 'POINT', 'Point (Farm Location)'
        POLYGON = 'POLYGON', 'Polygon (Barangay Boundary)'

    geospatial_id = models.AutoField(primary_key=True)

    # Only one of these two will be filled in per record — a farm
    # location record points to a Farm, a boundary record points to
    # a Barangay.
    farm = models.ForeignKey(Farm, on_delete=models.CASCADE, null=True, blank=True, related_name='geospatial_records')
    barangay = models.ForeignKey(Barangay, on_delete=models.CASCADE, null=True, blank=True, related_name='geospatial_records')

    geometry_type = models.CharField(max_length=20, choices=GeometryType.choices)

    # This is the actual map shape (a dot for a farm, or an outline
    # for a barangay). SRID 4326 just means "use standard GPS
    # coordinates (latitude/longitude)" — the same system your phone's
    # GPS uses.
    geometry_data = models.GeometryField(srid=4326)

    map_layer = models.CharField(max_length=100, blank=True)  # which map layer this belongs to, e.g. "Farms 2026"
    spatial_reference = models.CharField(max_length=50, default='EPSG:4326')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'{self.geometry_type} #{self.geospatial_id}'


class Crop(models.Model):
    """
    A type of crop that can be planted, e.g. Rice, Corn, Vegetables.

    This is a simple reference list — it doesn't say who planted
    what or when, that's what SeasonalCropRecord is for.
    """
    crop_id = models.AutoField(primary_key=True)
    crop_name = models.CharField(max_length=100, unique=True)
    crop_category = models.CharField(max_length=100, blank=True)  # e.g. "Cereal", "Vegetable", "Root Crop"
    description = models.TextField(blank=True)

    def __str__(self):
        return self.crop_name


class SeasonalCropRecord(models.Model):
    """
    One entry of "this farm grew this crop during this season."

    This is what makes the system able to track crop rotation —
    for example, the same farm growing rice in the wet season and
    corn in the dry season, which the old paper-based system
    couldn't record.
    """

    class Season(models.TextChoices):
        WET = 'WET', 'Wet Season'
        DRY = 'DRY', 'Dry Season'

    class Status(models.TextChoices):
        # How this particular crop entry came to be in the system.
        PREDICTED = 'PREDICTED', 'Predicted (Pre-filled)'   # system guessed based on past seasons
        CONFIRMED = 'CONFIRMED', 'Confirmed'                # staff confirmed the guess was correct
        MANUAL = 'MANUAL', 'Manually Entered'               # staff typed it in themselves
        BAT_REPORT = 'BAT_REPORT', 'Updated via BAT Report' # a field technician updated it from the barangay

    crop_record_id = models.AutoField(primary_key=True)
    farm = models.ForeignKey(Farm, on_delete=models.CASCADE, related_name='crop_records')
    crop = models.ForeignKey(Crop, on_delete=models.PROTECT, related_name='crop_records')
    user = models.ForeignKey(UserAccount, on_delete=models.SET_NULL, null=True, blank=True, related_name='recorded_crops')

    season = models.CharField(max_length=10, choices=Season.choices)
    cropping_schedule = models.CharField(max_length=50, blank=True, help_text='e.g. "2026 Wet"')
    size_ha = models.DecimalField(max_digits=8, decimal_places=4, null=True, blank=True)  # area planted, in hectares
    number_of_heads_trees = models.PositiveIntegerField(null=True, blank=True)  # for livestock or fruit trees, if applicable
    organic_agri = models.BooleanField(default=False)  # was this grown using organic farming methods?
    planting_date = models.DateField(null=True, blank=True)
    harvest_date = models.DateField(null=True, blank=True)
    yield_quantity = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)  # how much was harvested
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.MANUAL)
    remarks = models.TextField(blank=True)
    date_recorded = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            # This stops the same farm from having two records for
            # the exact same season and cropping period — keeps the
            # data from getting duplicated or contradictory.
            models.UniqueConstraint(fields=['farm', 'season', 'cropping_schedule'], name='unique_farm_season_schedule')
        ]

    def __str__(self):
        return f'{self.farm} - {self.crop} ({self.season})'


class AllocationRecord(models.Model):
    """
    A record of resources (like seeds or fertilizer) given out to a
    barangay during a specific season.

    This is what lets the office prove, with real numbers, that
    resources were distributed fairly instead of just splitting
    everything evenly across all 20 barangays.
    """
    allocation_id = models.AutoField(primary_key=True)
    barangay = models.ForeignKey(Barangay, on_delete=models.CASCADE, related_name='allocation_records')
    user = models.ForeignKey(UserAccount, on_delete=models.SET_NULL, null=True, blank=True, related_name='allocation_records')

    season = models.CharField(max_length=10)
    resource_type = models.CharField(max_length=100)  # e.g. "Rice Seeds", "Fertilizer"
    quantity_allocated = models.DecimalField(max_digits=12, decimal_places=2)
    allocation_date = models.DateTimeField(auto_now_add=True)
    recipient_count = models.PositiveIntegerField(default=0)  # how many farmers received this
    remarks = models.TextField(blank=True)

    def __str__(self):
        return f'{self.resource_type} - {self.barangay} ({self.season})'


class SpatialAnalysis(models.Model):
    """
    A saved result from the system's rule-based analysis, showing
    how "high priority" a barangay is for receiving agricultural
    programs or resources.

    This is not calculated by AI — it's simple IF/THEN rules (for
    example: "IF farmer count is high AND crop diversity is high,
    THEN priority = High") applied to the data already in the system.
    """

    class Priority(models.TextChoices):
        HIGH = 'HIGH', 'High'
        MEDIUM = 'MEDIUM', 'Medium'
        LOW = 'LOW', 'Low'

    analysis_id = models.AutoField(primary_key=True)
    barangay = models.ForeignKey(Barangay, on_delete=models.CASCADE, related_name='spatial_analyses')
    geospatial_data = models.ForeignKey(
        GeospatialData, on_delete=models.SET_NULL, null=True, blank=True, related_name='spatial_analyses'
    )

    analysis_date = models.DateTimeField(auto_now_add=True)
    total_farm_area = models.DecimalField(max_digits=10, decimal_places=4, null=True, blank=True)

    # Stores a small breakdown like {"Rice": 45, "Corn": 30} — kept
    # flexible since the number of crop types can grow over time.
    crop_distribution = models.JSONField(null=True, blank=True)

    suitability_score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)  # a 0-100 score
    priority_level = models.CharField(max_length=10, choices=Priority.choices, blank=True)
    recommended_crop = models.CharField(max_length=100, blank=True)
    recommendation = models.TextField(blank=True)  # a plain-language explanation of why this score was given
    generated_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.barangay} - {self.priority_level} ({self.suitability_score})'


class ActivityLog(models.Model):
    """
    A record of "who did what, and when" in the system — used for
    accountability and to satisfy the audit trail requirement
    (so the office can always answer "who changed this record?").
    """
    log_id = models.AutoField(primary_key=True)
    user = models.ForeignKey(UserAccount, on_delete=models.SET_NULL, null=True, blank=True, related_name='activity_logs')

    activity_type = models.CharField(max_length=50)  # e.g. "LOGIN", "CREATE", "UPDATE", "DELETE", "EXPORT"
    module_name = models.CharField(max_length=100, blank=True)  # which part of the system this happened in
    activity_description = models.TextField(blank=True)
    activity_date = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)

    def __str__(self):
        return f'{self.user} - {self.activity_type} ({self.activity_date})'