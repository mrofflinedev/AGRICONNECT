from datetime import date, timedelta
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.utils import timezone
from apps.users.models import User, FarmerProfile, BuyerProfile, TransporterProfile
from apps.locations.models import County, SubCounty, MarketCenter
from apps.marketplace.models import Category, ProductListing
from apps.advisory.models import MarketPriceBenchmark, SeasonalCropCalendar

class Command(BaseCommand):
    help = "Seeds sample verified farmers, buyers, produce listings, and regional market price benchmarks"

    def handle(self, *args, **kwargs):
        hb = County.objects.filter(name="Homa Bay").first()
        ksm = County.objects.filter(name="Kisumu").first()
        nbi = County.objects.filter(name="Nairobi").first()
        nkr = County.objects.filter(name="Nakuru").first()

        hb_town = SubCounty.objects.filter(name="Homa Bay Town", county=hb).first()
        kasipul = SubCounty.objects.filter(name="Kasipul", county=hb).first()
        mbita = SubCounty.objects.filter(name="Mbita", county=hb).first()

        # 1. Create Verified Farmer (Blue Tick)
        farmer, created = User.objects.get_or_create(
            email="otieno.farm@agriconnect.co.ke",
            defaults={
                "phone_number": "0711223344",
                "full_name": "Samuel Otieno",
                "role": "FARMER",
                "kyc_status": "APPROVED",
                "is_profile_completed": True,
                "region": "Nyanza",
                "county": hb,
                "sub_county": kasipul,
                "bio": "Organic maize, tomatoes, and groundnut farmer in Oyugis, Homa Bay."
            }
        )
        if created:
            farmer.set_password("Farmer@123")
            farmer.save()
            FarmerProfile.objects.create(
                user=farmer,
                farm_name="Oyugis Green Valley Farm",
                primary_crops=["Tomatoes", "Dry White Maize", "Groundnuts"],
                farm_location="Kasipul, Oyugis",
                farm_size=Decimal("6.50")
            )

        # 2. Create Verified Buyer (Blue Tick)
        buyer, b_created = User.objects.get_or_create(
            email="procurement@lakeviewhotel.co.ke",
            defaults={
                "phone_number": "0722334455",
                "full_name": "Grace Akinyi",
                "role": "BUYER",
                "kyc_status": "APPROVED",
                "is_profile_completed": True,
                "region": "Nyanza",
                "county": hb,
                "sub_county": hb_town,
            }
        )
        if b_created:
            buyer.set_password("Buyer@123")
            buyer.save()
            BuyerProfile.objects.create(
                user=buyer,
                business_name="Lakeview Resort & Kitchen",
                business_type="Hotel",
                business_location="Homa Bay Town",
                business_size=Decimal("4500.00")
            )

        # 3. Create Sample Produce Listings (Auto-generates Traceability QR Codes)
        veg_cat = Category.objects.filter(name="Tomatoes").first() or Category.objects.first()
        fish_cat = Category.objects.filter(name="Fresh Tilapia").first() or Category.objects.first()
        equip_cat = Category.objects.filter(name="Solar Water Pump & Irrigation").first() or Category.objects.first()

        if hb and kasipul and veg_cat:
            ProductListing.objects.get_or_create(
                seller=farmer,
                title="Grade 1 Roma Tomatoes (Farm Fresh)",
                defaults={
                    "category": veg_cat,
                    "listing_type": "PRODUCE",
                    "description": "Freshly harvested organic Roma tomatoes sorted in 50kg crates.",
                    "price_per_unit": Decimal("3200.00"),
                    "unit": "crate",
                    "available_units": 40,
                    "minimum_order_quantity": 2,
                    "quality_grade": "GRADE_1",
                    "is_organic": True,
                    "harvest_status": "HARVESTED",
                    "harvest_date": date.today(),
                    "inputs_used": "Compost manure & neem organic foliar feed",
                    "is_perishable": True,
                    "expires_at": timezone.now() + timedelta(days=5),
                    "county": hb,
                    "sub_county": kasipul,
                    "market_center": MarketCenter.objects.filter(name="Oyugis Market").first(),
                }
            )

        if hb and mbita and fish_cat:
            ProductListing.objects.get_or_create(
                seller=farmer,
                title="Lake Victoria Fresh Tilapia (Size 3)",
                defaults={
                    "category": fish_cat,
                    "listing_type": "SURPLUS_FLASH",
                    "description": "Morning catch from Mbita landing beach, chilled and ready for bulk dispatch.",
                    "price_per_unit": Decimal("450.00"),
                    "unit": "kg",
                    "available_units": 120,
                    "minimum_order_quantity": 10,
                    "quality_grade": "GRADE_1",
                    "is_perishable": True,
                    "expires_at": timezone.now() + timedelta(hours=18),
                    "county": hb,
                    "sub_county": mbita,
                    "market_center": MarketCenter.objects.filter(name="Mbita Point Fish & Produce Market").first(),
                }
            )

        if hb and hb_town and equip_cat:
            ProductListing.objects.get_or_create(
                seller=farmer,
                title="Portable Solar Irrigation Pump Rental",
                defaults={
                    "category": equip_cat,
                    "listing_type": "EQUIPMENT",
                    "description": "High-flow solar water pump with 100m hosepipe for smallholder plots.",
                    "price_per_unit": Decimal("800.00"),
                    "unit": "hour",
                    "available_units": 10,
                    "minimum_order_quantity": 2,
                    "county": hb,
                    "sub_county": hb_town,
                }
            )

        # 4. Seed Regional Price Heatmap Benchmarks
        if veg_cat:
            for cty, price in [(hb, 65), (ksm, 75), (nkr, 60), (nbi, 95)]:
                if cty:
                    MarketPriceBenchmark.objects.get_or_create(
                        commodity_name="Roma Tomatoes",
                        county=cty,
                        effective_date=date.today(),
                        defaults={
                            "category": veg_cat,
                            "average_price_per_unit": Decimal(str(price)),
                            "unit": "kg",
                        }
                    )

        self.stdout.write(self.style.SUCCESS("Demo farmers, buyers, QR-coded listings, and regional price benchmarks seeded!"))
